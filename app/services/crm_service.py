# app/services/crm_service.py
import os
from datetime import datetime, timezone
from typing import Optional

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.config import settings

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

_sheets_service = None

# Canonical column headers and their corresponding lead payload keys
HEADERS = [
    "Session ID",
    "Updated At",
    "Name",
    "Email",
    "Phone",
    "Property Type",
    "Location",
    "Budget",
    "Timeline",
    "Intent",
    "Qualification",
    "Property Code",
    "Selected Slot",
    "Event ID",
    "Summary",
]

FIELD_MAP = {
    "Session ID": "session_id",
    "Updated At": "_updated_at",
    "Name": "name",
    "Email": "email",
    "Phone": "phone",
    "Property Type": "property_type",
    "Location": "location",
    "Budget": "budget",
    "Timeline": "timeline",
    "Intent": "intent",
    "Qualification": "qualification",
    "Property Code": "property_code",
    "Selected Slot": "slot",
    "Event ID": "event_id",
    "Summary": "summary",
}


def _get_sheets_service():
    global _sheets_service
    if _sheets_service is not None:
        return _sheets_service

    creds_file = settings.GOOGLE_SERVICE_ACCOUNT_FILE
    if not creds_file or not os.path.exists(creds_file):
        raise RuntimeError(f"Service account file not found: {creds_file}")

    credentials = service_account.Credentials.from_service_account_file(
        creds_file, scopes=SCOPES
    )
    _sheets_service = build("sheets", "v4", credentials=credentials)
    return _sheets_service


def _ensure_headers(sheet, spreadsheet_id: str, tab: str) -> list[str]:
    """Ensure row 1 has headers; return the list of headers in column order."""
    existing = (
        sheet.values()
        .get(spreadsheetId=spreadsheet_id, range=f"{tab}!1:1")
        .execute()
        .get("values", [])
    )
    if existing and any(existing[0]):
        return existing[0]

    # Write canonical headers if row 1 is empty
    sheet.values().update(
        spreadsheetId=spreadsheet_id,
        range=f"{tab}!A1",
        valueInputOption="USER_ENTERED",
        body={"values": [HEADERS]},
    ).execute()
    return HEADERS


def sync_lead_to_sheet(lead_payload: dict) -> dict:
    """
    Append or update a lead row in Google Sheets.
    Matches existing rows by Session ID. Maps fields by header name.
    """
    spreadsheet_id = settings.GOOGLE_SHEETS_ID
    tab = settings.GOOGLE_SHEETS_TAB or "Leads"
    service = _get_sheets_service()
    sheet = service.spreadsheets()

    payload = {
        **lead_payload,
        "_updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    }

    try:
        headers = _ensure_headers(sheet, spreadsheet_id, tab)
        num_cols = len(headers)

        # Build row values according to the actual column order in the sheet
        row_values = []
        for h in headers:
            key = FIELD_MAP.get(h, h.lower().replace(" ", "_"))
            val = payload.get(key, "")
            row_values.append("" if val is None else str(val))

        # Read existing Session IDs from the "Session ID" column
        session_col_idx = headers.index("Session ID") if "Session ID" in headers else 0
        col_letter = chr(ord("A") + session_col_idx)

        existing = (
            sheet.values()
            .get(spreadsheetId=spreadsheet_id, range=f"{tab}!{col_letter}:{col_letter}")
            .execute()
            .get("values", [])
        )
        existing_ids = [r[0] for r in existing[1:] if r]  # skip header row

        session_id = str(lead_payload.get("session_id", ""))
        if session_id and session_id in existing_ids:
            row_index = existing_ids.index(session_id) + 2  # +1 for header, +1 for 1-based
            end_col = chr(ord("A") + num_cols - 1) if num_cols <= 26 else "Z"
            range_name = f"{tab}!A{row_index}:{end_col}{row_index}"
            sheet.values().update(
                spreadsheetId=spreadsheet_id,
                range=range_name,
                valueInputOption="USER_ENTERED",
                body={"values": [row_values]},
            ).execute()
            return {"status": "updated", "row": row_index}

        sheet.values().append(
            spreadsheetId=spreadsheet_id,
            range=f"{tab}!A1",
            valueInputOption="USER_ENTERED",
            insertDataOption="INSERT_ROWS",
            body={"values": [row_values]},
        ).execute()
        return {"status": "appended"}

    except HttpError as e:
        return {"status": "failed", "error": str(e)}