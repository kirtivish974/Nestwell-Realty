# app/schemas/lead.py
from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Literal, Optional

class LeadData(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    property_type: Optional[str] = None
    location: Optional[str] = None
    budget: Optional[str] = None
    timeline: Optional[str] = None
    intent: Optional[Literal["buy", "rent", "lease", "sell", "inquire"]] = None


class LeadCreate(LeadData):
    session_id: str
    qualification: Literal["hot", "warm", "cold", "incomplete"] = "incomplete"
    summary: Optional[str] = None


class BookingRequest(BaseModel):
    session_id: str
    slot_iso: str
    duration_minutes: int = 30
    timezone: str = "Asia/Kolkata"