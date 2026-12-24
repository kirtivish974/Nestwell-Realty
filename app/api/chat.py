# app/api/chat.py
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Literal

from app.rag.chain import answer_question
from app.agents.graph import run_lead_agent, _SESSION_CACHE

router = APIRouter()


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    session_id: str
    message: str
    history: list[ChatMessage] = []


class SourceRef(BaseModel):
    source: str | None = None
    document_title: str | None = None
    section: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    route: Literal["rag", "lead_agent"]
    answer: str
    sources: list[SourceRef] = []
    lead_state: dict | None = None


LEAD_KEYWORDS = {
    "book", "appointment", "schedule", "visit", "site visit", "tour",
    "buy", "rent", "lease", "interested", "contact me", "call me",
    "my budget", "my name is", "my phone", "my email",
    "timeline", "moving in", "move in", "preferred timeline",
    "crore", "cr", "lakh", "lac", "bhk",
}

FAQ_KEYWORDS = {
    "brokerage", "fee", "fees", "service fee", "gst", "charges",
    "policy", "nri", "loan", "home loan", "stamp duty", "registration",
    "how much", "what is", "what are", "explain", "process", "documents",
}

CONTINUATION_HINTS = [
    "your name", "your phone", "your email", "your budget",
    "timeline", "moving in", "available slots", "book",
    "site visit", "preferred timeline", "which slot",
]


def classify_intent(session_id: str, message: str, history: list[ChatMessage]) -> str:
    """Route to lead_agent if booking/lead intent is detected, else RAG."""
    text = message.lower().strip()

    # 0) Informational / fact-check phrasings ALWAYS go to RAG
    info_prefixes = (
        "can you confirm", "tell me", "do you have", "what is", "what are",
        "how much", "how many", "explain", "is it true", "does nestwell",
    )
    if any(text.startswith(p) or p in text[:50] for p in info_prefixes):
        return "rag"

    # 1) Explicit booking/action keywords go to lead_agent (NOT "confirm"/"yes")
    action_words = {"book", "schedule", "site visit", "appointment", "reserve"}
    if any(w in text for w in action_words):
        return "lead_agent"

    # 2) FAQ / informational questions go to RAG even in active session
    if any(kw in text for kw in FAQ_KEYWORDS) and ("?" in message or "what" in text or "how" in text):
        return "rag"

    # 3) Explicit lead keywords in the current message
    if any(kw in text for kw in LEAD_KEYWORDS):
        return "lead_agent"

    # 4) Active lead session in cache -> stay in lead_agent
    cached = _SESSION_CACHE.get(session_id)
    if cached and any(cached.get(f) for f in ("property_type", "budget", "timeline", "location", "intent")):
        return "lead_agent"

    # 5) Fallback: previous assistant turn was clearly a lead question
    if history:
        last_assistant = next(
            (m.content.lower() for m in reversed(history) if m.role == "assistant"),
            "",
        )
        if any(word in last_assistant for word in CONTINUATION_HINTS):
            return "lead_agent"

    return "rag"


@router.post("/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest):
    route = classify_intent(req.session_id, req.message, req.history)

    if route == "lead_agent":
        try:
            agent_result = run_lead_agent(
                session_id=req.session_id,
                message=req.message,
                history=[m.model_dump() for m in req.history],
            )
            return ChatResponse(
                session_id=req.session_id,
                route="lead_agent",
                answer=agent_result["answer"],
                sources=[],
                lead_state=agent_result.get("lead_state"),
            )
        except Exception as e:
            print(f"[chat_endpoint] lead_agent error: {e}")
            return ChatResponse(
                session_id=req.session_id,
                route="lead_agent",
                answer="Sorry, I ran into a temporary issue with that request. Could you rephrase or try again?",
                sources=[],
                lead_state=None,
            )

    try:
        rag_result = answer_question(
            question=req.message,
            history=[m.model_dump() for m in req.history],
        )
        return ChatResponse(
            session_id=req.session_id,
            route="rag",
            answer=rag_result["answer"],
            sources=rag_result["sources"],
        )
    except Exception as e:
        print(f"[chat_endpoint] RAG error: {e}")
        return ChatResponse(
            session_id=req.session_id,
            route="rag",
            answer="Sorry, I ran into a temporary issue answering that. Please try again in a moment.",
            sources=[],
        )