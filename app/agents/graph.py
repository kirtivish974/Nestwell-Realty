# app/agents/graph.py
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage

from app.agents.state import LeadState
from app.agents.nodes import (
    collect_node,
    qualify_node,
    retrieve_listings_node,
    respond_node,
    book_node,
)
from app.database.connection import SessionLocal
from app.database.crud import upsert_lead, create_appointment
from app.services.crm_service import sync_lead_to_sheet

_SESSION_CACHE: dict[str, dict] = {}

_PERSIST_KEYS = [
    "name", "email", "phone", "property_type", "location",
    "budget", "timeline", "intent", "missing_fields",
    "qualification", "ready_to_book", "booking_offered",
    "selected_property", "selected_slot", "available_slots",
    "booked_event_id", "booking_status",
]


def route_after_qualify(state: LeadState) -> str:
    if state.get("missing_fields"):
        return "respond"
    if state.get("selected_slot"):
        return "book"
    if not state.get("booking_offered"):
        return "retrieve_listings"
    return "respond"


def build_lead_graph():
    graph = StateGraph(LeadState)

    graph.add_node("collect", collect_node)
    graph.add_node("qualify", qualify_node)
    graph.add_node("retrieve_listings", retrieve_listings_node)
    graph.add_node("book", book_node)
    graph.add_node("respond", respond_node)

    graph.set_entry_point("collect")
    graph.add_edge("collect", "qualify")
    graph.add_conditional_edges(
        "qualify",
        route_after_qualify,
        {
            "respond": "respond",
            "retrieve_listings": "retrieve_listings",
            "book": "book",
        },
    )
    graph.add_edge("retrieve_listings", "respond")
    graph.add_edge("book", "respond")
    graph.add_edge("respond", END)

    return graph.compile()


_lead_graph = build_lead_graph()


def run_lead_agent(session_id: str, message: str, history: list[dict]) -> dict:
    cached = _SESSION_CACHE.get(session_id, {})

    messages = [
        HumanMessage(content=m["content"])
        for m in (history or [])
        if m.get("role") == "user"
    ]
    messages.append(HumanMessage(content=message))

    initial_state: LeadState = {
        "session_id": session_id,
        "messages": messages,
        "name": cached.get("name"),
        "email": cached.get("email"),
        "phone": cached.get("phone"),
        "property_type": cached.get("property_type"),
        "location": cached.get("location"),
        "budget": cached.get("budget"),
        "timeline": cached.get("timeline"),
        "intent": cached.get("intent"),
        "missing_fields": cached.get("missing_fields", []),
        "qualification": cached.get("qualification", "incomplete"),
        "ready_to_book": cached.get("ready_to_book", False),
        "booking_offered": cached.get("booking_offered", False),
        "selected_property": cached.get("selected_property"),
        "selected_slot": cached.get("selected_slot"),
        "available_slots": cached.get("available_slots", []),
        "listings_context": None,
        "booked_event_id": cached.get("booked_event_id"),
        "booking_status": cached.get("booking_status"),
        "reply": None,
    }

    final_state = _lead_graph.invoke(initial_state)

    lead_state = {
        "name": final_state.get("name"),
        "email": final_state.get("email"),
        "phone": final_state.get("phone"),
        "property_type": final_state.get("property_type"),
        "location": final_state.get("location"),
        "budget": final_state.get("budget"),
        "timeline": final_state.get("timeline"),
        "intent": final_state.get("intent"),
        "missing_fields": final_state.get("missing_fields"),
        "qualification": final_state.get("qualification"),
        "ready_to_book": final_state.get("ready_to_book"),
        "booking_offered": final_state.get("booking_offered"),
        "selected_property": final_state.get("selected_property"),
        "selected_slot": final_state.get("selected_slot"),
        "available_slots": final_state.get("available_slots"),
        "booked_event_id": final_state.get("booked_event_id"),
        "booking_status": final_state.get("booking_status"),
    }

    _SESSION_CACHE[session_id] = {
        **cached,
        **{k: lead_state.get(k) for k in _PERSIST_KEYS},
    }

    # Build a clean payload for Sheets + SQLite
    summary = (
        f"{lead_state.get('intent') or ''} "
        f"{lead_state.get('property_type') or ''} in "
        f"{lead_state.get('location') or ''} "
        f"({lead_state.get('budget') or ''})"
    ).strip()

    lead_payload = {
        "session_id": session_id,
        "name": lead_state.get("name"),
        "email": lead_state.get("email"),
        "phone": lead_state.get("phone"),
        "property_type": lead_state.get("property_type"),
        "location": lead_state.get("location"),
        "budget": lead_state.get("budget"),
        "timeline": lead_state.get("timeline"),
        "intent": lead_state.get("intent"),
        "qualification": lead_state.get("qualification"),
        "property_code": lead_state.get("selected_property"),
        "slot": lead_state.get("selected_slot"),
        "event_id": lead_state.get("booked_event_id"),
        "summary": summary,
    }

    db = SessionLocal()
    try:
        upsert_lead(
            db,
            session_id=session_id,
            data={
                **{k: lead_state.get(k) for k in [
                    "name", "email", "phone", "property_type",
                    "location", "budget", "timeline", "intent", "qualification",
                ]},
                "summary": summary,
            },
        )

        # Sync to Google Sheets whenever we have at least some lead data
        if any([
            lead_state.get("name"),
            lead_state.get("email"),
            lead_state.get("phone"),
            lead_state.get("property_type"),
        ]):
            sync_result = sync_lead_to_sheet(lead_payload)
            if sync_result.get("status") == "failed":
                print(f"[crm_service] Sheet sync failed: {sync_result.get('error')}")

        if final_state.get("booked_event_id"):
            create_appointment(
                db=db,
                session_id=session_id,
                slot_iso=final_state["selected_slot"] or final_state["booked_event_id"],
                event_id=final_state["booked_event_id"],
            )
    finally:
        db.close()

    return {
        "answer": final_state.get("reply") or "Could you tell me more about your requirement?",
        "lead_state": lead_state,
    }