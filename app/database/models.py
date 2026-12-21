# app/database/models.py
from sqlalchemy import Column, Integer, String, Text, DateTime
from datetime import datetime
from app.database.connection import Base


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True, nullable=False)
    name = Column(String)
    email = Column(String)
    phone = Column(String)
    property_type = Column(String)
    location = Column(String)
    budget = Column(String)
    timeline = Column(String)
    intent = Column(String)
    qualification = Column(String, default="incomplete")
    summary = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True, nullable=False)
    slot_iso = Column(String, nullable=False)
    duration_minutes = Column(Integer, default=30)
    timezone = Column(String, default="Asia/Kolkata")
    event_id = Column(String)
    status = Column(String, default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)