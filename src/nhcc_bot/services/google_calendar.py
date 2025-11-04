import datetime as dt
from typing import Optional, List
from google.oauth2 import service_account
from googleapiclient.discovery import build

from ..config.settings import settings


SCOPES = ["https://www.googleapis.com/auth/calendar"]
_service = None


def _build_service():
    credentials = service_account.Credentials.from_service_account_file(
        settings.GOOGLE_API_CREDENTIALS, scopes=SCOPES
    )
    return build("calendar", "v3", credentials=credentials)


def _get_service():
    global _service
    if _service is None:
        _service = _build_service()
    return _service


def list_upcoming_events(max_results: int = 10):
    now = dt.datetime.utcnow().isoformat() + "Z"  # 'Z' indicates UTC time
    service = _get_service()
    events_result = (
        service.events()
        .list(
            calendarId=settings.CALENDAR_ID,
            timeMin=now,
            maxResults=max_results,
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
    )
    return events_result.get("items", [])


def is_time_slot_available(start_iso: str, end_iso: str) -> bool:
    service = _get_service()
    body = {
        "timeMin": start_iso,
        "timeMax": end_iso,
        "items": [{"id": settings.CALENDAR_ID}],
    }
    fb = service.freebusy().query(body=body).execute()
    busy = fb["calendars"][settings.CALENDAR_ID].get("busy", [])
    return len(busy) == 0


def create_event(
    start_time: str,
    end_time: str,
    summary: str,
    *,
    attendee_emails: Optional[List[str]] = None,
    send_invites: bool = True,
    description: Optional[str] = None,
):
    service = _get_service()
    event = {
        "summary": summary,
        "start": {
            "dateTime": start_time,
            "timeZone": "America/New_York",
        },
        "end": {
            "dateTime": end_time,
            "timeZone": "America/New_York",
        },
    }
    if description:
        event["description"] = description
    if attendee_emails:
        event["attendees"] = [{"email": e} for e in attendee_emails]

    try:
        kwargs = {}
        if send_invites:
            kwargs["sendUpdates"] = "all"
        event = (
            service.events()
            .insert(calendarId=settings.CALENDAR_ID, body=event, **kwargs)
            .execute()
        )
        return event
    except Exception as e:
        print(f"An error occurred: {e}")
        raise
