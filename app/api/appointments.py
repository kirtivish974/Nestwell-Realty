# app/api/appointments.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.crud import create_appointment
from app.services.booking_service import search_available_slots, create_booking
from app.services.notification_service import send_sales_notification

router = APIRouter()


@router.get("/appointments/slots")
def list_slots(days_ahead: int = 3):
    return {"slots": search_available_slots(days_ahead=days_ahead)}


@router.post("/appointments/book")
def book_appointment(session_id: str, slot_iso: str, db: Session = Depends(get_db)):
    result = create_booking(session_id=session_id, slot_iso=slot_iso)

    if result.get("status") != "confirmed":
        raise HTTPException(
            status_code=502,
            detail=f"Calendar booking failed: {result.get('error', 'unknown error')}",
        )

    appt = create_appointment(
        db=db,
        session_id=session_id,
        slot_iso=slot_iso,
        event_id=result.get("event_id"),
    )
    send_sales_notification(
        subject="New Nestwell Realty appointment booked",
        body=(
            f"Session: {session_id}\n"
            f"Slot: {slot_iso}\n"
            f"Event ID: {result.get('event_id')}\n"
            f"Event link: {result.get('html_link', 'n/a')}"
        ),
    )
    return {"appointment_id": appt.id, "booking": result}