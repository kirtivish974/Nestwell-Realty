# app/services/booking_service.py
import os
from datetime import datetime, timedelta
from typing import Optional

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.config import settings

SCOPES = ["https://www.googleapis.com/auth/calendar"]

_service = None


def _get_calendar_service():
    global _service
    if _service is not None:
        return _service

    creds_file = settings.GOOGLE_SERVICE_ACCOUNT_FILE
    if not creds_file or not os.path.exists(creds_file):
        raise RuntimeError(f"Service account file not found: {creds_file}")

    credentials = service_account.Credentials.from_service_account_file(
        creds_file, scopes=SCOPES
    )
    _service = build("calendar", "v3", credentials=credentials)
    return _service


def search_available_slots(
    calendar_id: Optional[str] = None,
    days_ahead: int = 7,
    slot_duration_minutes: int = 30,
    timezone: str = "Asia/Kolkata",
) -> list[str]:
    """
    Query free/busy from Google Calendar and return available slots as ISO strings.
    """
    calendar_id = calendar_id or settings.GOOGLE_CALENDAR_ID
    service = _get_calendar_service()

    now = datetime.utcnow()
    time_min = now.isoformat() + "Z"
    time_max = (now + timedelta(days=days_ahead)).isoformat() + "Z"

    try:
        body = {
            "timeMin": time_min,
            "timeMax": time_max,
            "items": [{"id": calendar_id}],
        }
        freebusy = service.freebusy().query(body=body).execute()
        busy_periods = freebusy.get("calendars", {}).get(calendar_id, {}).get("busy", [])
    except HttpError as e:
        raise RuntimeError(f"Calendar API error: {e}") from e

    # Generate candidate slots (9 AM - 6 PM, every 30 min) and filter out busy ones
    busy_ranges = []
    for b in busy_periods:
        start = datetime.fromisoformat(b["start"].replace("Z", "+00:00"))
        end = datetime.fromisoformat(b["end"].replace("Z", "+00:00"))
        busy_ranges.append((start, end))

    slots = []
    current = now.replace(hour=9, minute=0, second=0, microsecond=0)
    end_of_day = current.replace(hour=18, minute=0)

    for _ in range(days_ahead):
        while current < end_of_day:
            slot_end = current + timedelta(minutes=slot_duration_minutes)
            conflict = any(
                not (slot_end <= b_start or current >= b_end)
                for b_start, b_end in busy_ranges
            )
            if not conflict:
                slots.append(current.isoformat())
            current += timedelta(minutes=slot_duration_minutes)
        current = (current + timedelta(days=1)).replace(hour=9, minute=0)
        end_of_day = current.replace(hour=18, minute=0)

    return slots[:10]  # return at most 10 slots


def create_booking(
    session_id: str,
    slot_iso: str,
    calendar_id: Optional[str] = None,
    summary: Optional[str] = None,
    description: Optional[str] = None,
) -> dict:
    """
    Create a calendar event. Returns {"status": "confirmed", "event_id": ...} or mock.
    """
    calendar_id = calendar_id or settings.GOOGLE_CALENDAR_ID
    service = _get_calendar_service()

    start = datetime.fromisoformat(slot_iso)
    end = start + timedelta(minutes=30)

    event_body = {
        "summary": summary or f"Nestwell Site Visit — {session_id}",
        "description": description or f"Booked via AI Concierge. Session: {session_id}",
        "start": {"dateTime": start.isoformat(), "timeZone": "Asia/Kolkata"},
        "end": {"dateTime": end.isoformat(), "timeZone": "Asia/Kolkata"},
    }

    try:
        event = (
            service.events()
            .insert(calendarId=calendar_id, body=event_body)
            .execute()
        )
        return {
            "status": "confirmed",
            "event_id": event.get("id"),
            "html_link": event.get("htmlLink"),
        }
    except HttpError as e:
        return {
            "status": "failed",
            "error": str(e),
        }

# Backwards-compatible alias used by app/api/appointments.py
get_available_slots = search_available_slots