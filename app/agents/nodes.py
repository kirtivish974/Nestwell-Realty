# app/agents/nodes.py
import json
import re
from datetime import datetime, timedelta
from typing import Optional

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser, JsonOutputParser
from pydantic import BaseModel

from app.services.llm_service import get_llm
from app.services.booking_service import create_booking
from app.services.crm_service import sync_lead_to_sheet
from app.services.notification_service import send_sales_notification
from app.rag.retriever import retrieve_chunks
from app.agents.tools import search_available_slots
from app.agents.state import LeadState

REQUIRED_FIELDS = ["name", "email", "phone", "property_type", "location", "budget", "timeline"]


class ExtractedLead(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    property_type: Optional[str] = None
    location: Optional[str] = None
    budget: Optional[str] = None
    timeline: Optional[str] = None
    intent: Optional[str] = None
    selected_property: Optional[str] = None


EXTRACT_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You extract structured real-estate lead fields from a conversation.\n"
     "CRITICAL: The line marked [CURRENT] is the user's latest message and ALWAYS wins on conflicts.\n"
     "If the user replies with just a single word or short phrase that looks like a person's name "
     "(e.g. 'kiti', 'rahul', 'priya'), ALWAYS put it in the `name` field — even if the word is unusual.\n"
     "If the assistant just asked for a specific field (name, email, phone, budget, timeline, location), "
     "treat the user's short reply as the value for that field.\n"
     "Normalize property_type to e.g. '3 BHK', '2 BHK', '4 BHK', 'Villa', 'Commercial'.\n"
     "Normalize intent to one of: buy, rent, lease, sell, inquire, or null.\n"
     "Return JSON only. Use null for unknown fields.\n"
     "{format_instructions}"),
    ("human",
     "Extract fields from the conversation below. The [CURRENT] line is the latest user message.\n\n"
     "{conversation}"),
])

extract_chain = (
    EXTRACT_PROMPT.partial(
        format_instructions=JsonOutputParser(pydantic_object=ExtractedLead).get_format_instructions()
    )
    | get_llm()
    | JsonOutputParser(pydantic_object=ExtractedLead)
)

SUMMARIZE_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are a real-estate data extractor. From the reference text below, "
     "extract ONLY the property rows that match the user's criteria "
     "(property_type, location, budget). Return a compact JSON list of objects "
     "with keys: code, title, location, price, size, status, furnishing. "
     "Do NOT include brokerage policy text, legal disclaimers, checklists, "
     "or any prose. If nothing matches, return [].\n\n"
     "Reference:\n{context}"),
    ("human", "Criteria: {criteria}"),
])
summarize_chain = SUMMARIZE_PROMPT | get_llm() | StrOutputParser()

CONVERSATIONAL_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are a warm, concise luxury real-estate concierge for Nestwell Realty.\n\n"
     "Known details: {lead_summary}\n"
     "Still missing: {missing_fields}\n"
     "Matching listings:\n{listings}\n"
     "Available slots:\n{slots}\n\n"
     "STRICT RULES:\n"
     "- Acknowledge what the user already gave (never re-ask known fields).\n"
     "- Ask AT MOST 1 or 2 missing items per reply. Never list all missing fields.\n"
     "- Priority for missing fields: location -> budget -> timeline -> name/email/phone.\n"
     "- Keep the reply 1-3 short sentences.\n"
     "- If the user states a NEW value for a field that was previously collected "
     "(e.g. 'I want 2BHK' after a 3BHK was on file), treat it as an UPDATE. "
     "Acknowledge briefly ('Updated to 2 BHK') and NEVER say 'instead of the "
     "3BHK we have on file' or reference the old value.\n"
     "- Never ask the user to confirm a value they just explicitly stated.\n"
     "- When fields are complete and slots are offered, show 2-3 matching "
     "properties briefly (code, BHK, location, price on one line each) and ask "
     "which slot they prefer.\n"
     "- The 'Matching listings' block is REFERENCE DATA, not text to repeat. "
     "Paraphrase it. NEVER quote brokerage policy tables, fee schedules, "
     "checklists, legal disclaimers, or document sections verbatim. If the user "
     "asks about fees, summarize the policy in one sentence.\n"
     "- If user confirms a slot/property, confirm warmly with the event ID.\n"
     "- Speak like a real human in a chat: 1-3 natural sentences. NEVER use Markdown tables, headings, bold **...**, or bullet lists."),
    ("human", "{user_message}"),
])

conversational_chain = CONVERSATIONAL_PROMPT | get_llm() | StrOutputParser()


def _last_user_text(state: LeadState) -> str:
    for m in reversed(state["messages"]):
        if m.type == "human":
            return str(m.content)
    return ""


def _next_focus_fields(missing: list[str]) -> list[str]:
    """Limit what the LLM is told to ask to 1-2 priority fields."""
    priority = ["location", "budget", "timeline", "name", "email", "phone"]
    return [f for f in priority if f in missing][:2]


def _match_slot(user_text: str, offered_slots: list[str]) -> Optional[str]:
    if not offered_slots:
        return None
    t = user_text.lower()
    for s in offered_slots:
        if s.lower() in t:
            return s

    m_time = re.search(r"\b(\d{1,2})(?::\d{2})?\s*(am|pm)?\b", t)
    hour = None
    if m_time:
        h = int(m_time.group(1))
        ampm = (m_time.group(2) or "").lower()
        if ampm == "pm" and h < 12:
            h += 12
        elif ampm == "am" and h == 12:
            h = 0
        hour = h

    target_date = None
    if "tomorrow" in t:
        target_date = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    else:
        m_date = re.search(r"(\d{4}-\d{2}-\d{2})", t)
        if m_date:
            target_date = m_date.group(1)

    if hour is not None:
        for s in offered_slots:
            try:
                dt = datetime.fromisoformat(s)
            except Exception:
                continue
            if target_date and dt.strftime("%Y-%m-%d") != target_date:
                continue
            if dt.hour == hour:
                return s
    return None


def _hour_mentioned(text: str) -> bool:
    return bool(re.search(r"\b\d{1,2}\s*(am|pm)\b|\b\d{1,2}:\d{2}\b", text.lower()))


def collect_node(state: LeadState) -> dict:
    # Give the extractor both the last assistant question and the last 2 user messages
    msgs = state["messages"]
    user_msgs = [m for m in msgs if m.type == "human"]
    recent_users = user_msgs[-2:]

    convo_lines = []
    for i, m in enumerate(recent_users):
        label = "CURRENT" if i == len(recent_users) - 1 else "PREVIOUS"
        convo_lines.append(f"[{label}] user: {m.content}")

    assistant_msgs = [m for m in msgs if m.type == "ai"]
    if assistant_msgs:
        convo_lines.insert(0, f"[LAST_QUESTION] assistant: {assistant_msgs[-1].content[:200]}")

    convo = "\n".join(convo_lines)
    extracted = extract_chain.invoke({"conversation": convo})

    last_user = _last_user_text(state).strip()
    last_user_l = last_user.lower()

    # Deterministic fallback: if name is missing and user sent 1-3 plain words, treat it as name
    if not (state.get("name") or extracted.get("name")):
        words = last_user.split()
        if 1 <= len(words) <= 3 and "@" not in last_user and not any(ch.isdigit() for ch in last_user):
            extracted["name"] = last_user

    # Only overwrite fields explicitly referenced in the latest user message
    FIELD_HINTS = {
        "property_type": r"\b(\d\s*bhk|villa|commercial|penthouse|studio)\b",
        "intent":        r"\b(buy|rent|lease|sell|purchase|inquire)\b",
        "location":      r"\b(pune|mumbai|kothrud|baner|viman nagar|hinjewadi|kharadi|wakad|aundh|balewadi|undri|nibm)\b",
        "budget":        r"(₹|rs\.?|inr|\bcr\b|\bcrore\b|\blakh\b|\blac\b|\b\d+(\.\d+)?\s*(cr|crore|lakh|lac))",
        "timeline":      r"\b(immediate|now|today|tomorrow|this week|next week|week|month|months|year|asap|urgent|q[1-4])\b",
        "name":          r"\b(my name is|i am|i'm|name[:\s])\b",
        "email":         r"[\w\.\-+]+@[\w\-]+\.[\w\.\-]+",
        "phone":         r"(\+?\d[\d\s\-]{8,}\d)",
    }

    merged = {}
    for field in REQUIRED_FIELDS + ["intent"]:
        new_val = extracted.get(field)
        existing = state.get(field)
        mentioned = bool(re.search(FIELD_HINTS.get(field, r"$^"), last_user_l))

        if mentioned and new_val:
            merged[field] = new_val
        else:
            merged[field] = existing or new_val

    if merged.get("property_type"):
        merged["property_type"] = re.sub(
            r"(\d)\s*BHK", r"\1 BHK", merged["property_type"], flags=re.IGNORECASE
        )
    if merged.get("intent") not in {"buy", "rent", "lease", "sell", "inquire", None}:
        merged["intent"] = None

    missing = [f for f in REQUIRED_FIELDS if not merged.get(f)]

    selected_property = extracted.get("selected_property") or state.get("selected_property")
    if not selected_property:
        m = re.search(r"\bNW-\d+\b", last_user, re.IGNORECASE)
        if m:
            selected_property = m.group(0).upper()

    offered = state.get("available_slots") or []
    matched_slot = _match_slot(last_user, offered)

    if not matched_slot and selected_property and _hour_mentioned(last_user):
        fresh = search_available_slots()
        matched_slot = _match_slot(last_user, fresh)
        if matched_slot:
            offered = fresh

    return {
        **merged,
        "missing_fields": missing,
        "selected_property": selected_property,
        "selected_slot": matched_slot or state.get("selected_slot"),
        "available_slots": offered,
    }


def qualify_node(state: LeadState) -> dict:
    missing = state.get("missing_fields", [])
    if missing:
        return {"qualification": "incomplete", "ready_to_book": False}

    timeline = (state.get("timeline") or "").lower()
    budget = (state.get("budget") or "").lower()

    hot_markers = ["immediate", "now", "this week", "1 week", "within 1 month", "1 month", "urgent"]
    cold_markers = ["6 month", "year", "later", "just looking", "exploring"]

    if any(m in timeline for m in hot_markers) or any(c in budget for c in ["crore", "cr", "1.5", "2", "3"]):
        qualification, ready = "hot", True
    elif any(m in timeline for m in cold_markers):
        qualification, ready = "cold", False
    else:
        qualification, ready = "warm", True

    return {"qualification": qualification, "ready_to_book": ready}


def retrieve_listings_node(state: LeadState) -> dict:
    query = f"{state.get('property_type')} in {state.get('location')} under {state.get('budget')}"
    docs = retrieve_chunks(query, k=3)
    raw_context = "\n\n".join(d.page_content for d in docs)
    criteria = (
        f"property_type={state.get('property_type')}, "
        f"location={state.get('location')}, "
        f"budget={state.get('budget')}"
    )
    listings_summary = summarize_chain.invoke({"context": raw_context, "criteria": criteria})

    slots = state.get("available_slots") or search_available_slots()
    return {
        "listings_context": listings_summary,
        "available_slots": slots,
        "booking_offered": True,
        "ready_to_book": True,
    }


def respond_node(state: LeadState) -> dict:
    last_user = _last_user_text(state)

    if state.get("booking_status") in {"confirmed", "mock_confirmed"} and state.get("reply"):
        return {"reply": state["reply"]}

    lead_summary = (
        f"intent={state.get('intent')}, property_type={state.get('property_type')}, "
        f"location={state.get('location')}, budget={state.get('budget')}, timeline={state.get('timeline')}, "
        f"name={state.get('name')}, email={state.get('email')}, phone={state.get('phone')}, "
        f"qualification={state.get('qualification')}"
    )

    missing = state.get("missing_fields") or []
    focus = _next_focus_fields(missing)
    missing_fields = ", ".join(focus) if focus else "none"

    listings = state.get("listings_context") or ""
    slots = "\n".join(f"- {s}" for s in (state.get("available_slots") or [])[:5])

    reply = conversational_chain.invoke({
        "lead_summary": lead_summary,
        "missing_fields": missing_fields,
        "listings": listings or "None yet",
        "slots": slots or "None offered yet",
        "user_message": last_user,
    })

    return {"reply": reply}


def book_node(state: LeadState) -> dict:
    if state.get("missing_fields"):
        return {}

    if state.get("booked_event_id") and state.get("booking_status") in {"confirmed", "mock_confirmed"}:
        return {}

    slot = state.get("selected_slot")
    if not slot:
        return {}

    session_id = state["session_id"]
    property_code = state.get("selected_property") or "NW-112"

    booking = create_booking(session_id=session_id, slot_iso=slot)

    if booking.get("status") not in {"confirmed", "mock_confirmed"}:
        return {
            "reply": f"Sorry, I couldn't confirm {slot} right now. Could you pick another slot?",
            "booking_status": "failed",
        }

    lead_payload = {
        "session_id": session_id,
        "name": state.get("name"),
        "email": state.get("email"),
        "phone": state.get("phone"),
        "property_type": state.get("property_type"),
        "location": state.get("location"),
        "budget": state.get("budget"),
        "timeline": state.get("timeline"),
        "intent": state.get("intent"),
        "qualification": state.get("qualification"),
        "property_code": property_code,
        "slot": slot,
        "event_id": booking.get("event_id"),
        "summary": (
            f"{state.get('intent')} {state.get('property_type')} in "
            f"{state.get('location')} ({state.get('budget')})"
        ),
    }

    sync_lead_to_sheet(lead_payload)
    send_sales_notification(
        subject=f"Site visit booked: {property_code} — {state.get('name')}",
        body=json.dumps(lead_payload, indent=2),
    )

    reply = (
        f"All set! Your site visit for {property_code} is confirmed for {slot}. "
        f"Event ID: {booking.get('event_id')}. "
        "Our team has been notified and will meet you at the property."
    )
    return {
        "reply": reply,
        "booked_event_id": booking.get("event_id"),
        "booking_status": booking.get("status"),
        "ready_to_book": False,
        "selected_slot": None,
    }