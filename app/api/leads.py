# app/api/leads.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.crud import get_lead_by_session, upsert_lead
from app.services.crm_service import sync_lead_to_sheet
from app.schemas.lead import LeadCreate

router = APIRouter()


@router.get("/leads/{session_id}")
def read_lead(session_id: str, db: Session = Depends(get_db)):
    lead = get_lead_by_session(db, session_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return lead


@router.post("/leads/{session_id}/sync")
def sync_lead(session_id: str, db: Session = Depends(get_db)):
    lead = get_lead_by_session(db, session_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    result = sync_lead_to_sheet({
        "session_id": lead.session_id,
        "name": lead.name,
        "email": lead.email,
        "phone": lead.phone,
        "property_type": lead.property_type,
        "location": lead.location,
        "budget": lead.budget,
        "timeline": lead.timeline,
        "qualification": lead.qualification,
    })
    return {"session_id": session_id, "crm": result}