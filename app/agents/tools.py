# app/agents/tools.py
from datetime import datetime, timedelta


def search_available_slots(days_ahead: int = 3, slots_per_day: int = 3) -> list[str]:
    base = datetime.now().replace(minute=0, second=0, microsecond=0)
    slots = []
    for d in range(1, days_ahead + 1):
        day = base + timedelta(days=d)
        for h in [10, 14, 17][:slots_per_day]:
            slot = day.replace(hour=h)
            slots.append(slot.isoformat())
    return slots


def request_booking(session_id: str, slot_iso: str) -> dict:
    return {
        "session_id": session_id,
        "slot": slot_iso,
        "status": "stub_confirmed",
        "event_id": f"demo-{session_id}-{slot_iso}",
    }