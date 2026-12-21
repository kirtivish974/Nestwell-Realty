# app/agents/state.py
from typing import TypedDict, Annotated, Optional, Literal
from langchain_core.messages import BaseMessage
import operator


class LeadState(TypedDict):
    session_id: str
    messages: Annotated[list[BaseMessage], operator.add]

    # Lead fields
    name: Optional[str]
    email: Optional[str]
    phone: Optional[str]
    property_type: Optional[str]
    location: Optional[str]
    budget: Optional[str]
    timeline: Optional[str]
    intent: Optional[str]

    # Qualification & booking state
    missing_fields: list[str]
    qualification: Literal["incomplete", "hot", "warm", "cold"]
    ready_to_book: bool
    booking_offered: bool

    selected_property: Optional[str]
    selected_slot: Optional[str]
    available_slots: list[str]

    # Retrieved listings text
    listings_context: Optional[str]

    # Booking confirmation
    booked_event_id: Optional[str]
    booking_status: Optional[str]

    # Final reply
    reply: Optional[str]