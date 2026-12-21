# app/database/crud.py
from sqlalchemy.orm import Session
from app.database.models import Lead, Appointment


def upsert_lead(db: Session, session_id: str, data: dict) -> Lead:
    lead = db.query(Lead).filter(Lead.session_id == session_id).first()
    if not lead:
        lead = Lead(session_id=session_id)
        db.add(lead)

    for field in [
        "name", "email", "phone", "property_type",
        "location", "budget", "timeline", "intent",
        "qualification", "summary",
    ]:
        val = data.get(field)
        if val is not None:
            setattr(lead, field, val)

    db.commit()
    db.refresh(lead)
    return lead


def get_lead_by_session(db: Session, session_id: str) -> Lead | None:
    return db.query(Lead).filter(Lead.session_id == session_id).first()


def create_appointment(db: Session, session_id: str, slot_iso: str, event_id: str | None = None) -> Appointment:
    appt = Appointment(
        session_id=session_id,
        slot_iso=slot_iso,
        event_id=event_id,
        status="confirmed" if event_id else "pending",
    )
    db.add(appt)
    db.commit()
    db.refresh(appt)
    return appt