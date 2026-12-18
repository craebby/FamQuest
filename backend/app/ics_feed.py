"""Kalender per Link abonnieren (ICS/iCal), z. B. ein öffentlicher iCloud-Kalender oder Untis.

Nur lesend: Der Link wird abgerufen, die Termine im geladenen Zeitraum werden zerlegt
(Serientermine als einzelne Vorkommen) und ersetzen die gespeicherten. Der Link enthält oft einen
geheimen Schlüssel; er wird verschlüsselt gespeichert und nie ganz angezeigt oder protokolliert.
"""

import datetime as dt
import hashlib
from dataclasses import dataclass
from urllib.parse import urlsplit, urlunsplit
from zoneinfo import ZoneInfo

import httpx2 as httpx
import icalendar
import recurring_ical_events

from app import calendar_sync
from app.config import get_settings
from app.logs import logger

PROVIDER = "ics"
# Der eine Kalender eines Abos.
EXTERNAL_ID = "feed"
# So oft wird ein Abo höchstens neu geladen; Untis und iCloud aktualisieren ohnehin selten.
RELOAD_AFTER = dt.timedelta(minutes=15)
# Größte angenommene Datei; Stundenpläne und Familienkalender sind weit kleiner.
MAX_BYTES = 10 * 1024 * 1024
TIMEOUT_SECONDS = 20
URL_MAX_LENGTH = 2000

# Tests setzen hier einen httpx.MockTransport ein.
transport: httpx.BaseTransport | None = None


class FeedError(Exception):
    """Fehler beim Abruf oder Zerlegen; `code` wird übersetzt angezeigt."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def configured() -> bool:
    """Ohne Schlüssel lässt sich der Link nicht verschlüsselt speichern."""
    return bool(get_settings().token_encryption_key)


def normalize_url(raw: str) -> str:
    """`webcal://` wird `https://`; nur http(s) mit Host. Sonst `calendar.feed_invalid_url`."""
    url = raw.strip()
    parts = urlsplit(url)
    scheme = parts.scheme.lower()
    if scheme in ("webcal", "webcals"):
        scheme = "https"
    if scheme not in ("http", "https") or not parts.hostname or len(url) > URL_MAX_LENGTH:
        raise FeedError("calendar.feed_invalid_url")
    return urlunsplit((scheme, parts.netloc, parts.path, parts.query, ""))


def host_of(url: str) -> str:
    """Zur Anzeige: nur der Host, ohne Pfad und Schlüssel."""
    return (urlsplit(url).hostname or "")[:254]


def account_id_for(url: str) -> str:
    """Erkennt doppelte Abos, ohne den Link selbst zu speichern."""
    return hashlib.sha256(url.encode()).hexdigest()


def fetch(url: str) -> bytes:
    try:
        with (
            httpx.Client(
                timeout=TIMEOUT_SECONDS, follow_redirects=True, transport=transport
            ) as client,
            client.stream("GET", url, headers={"Accept": "text/calendar, */*"}) as response,
        ):
            if response.status_code in (401, 403, 404, 410):
                raise FeedError("calendar.feed_not_found")
            if response.status_code >= 400:
                raise FeedError("calendar.feed_unreachable")
            data = bytearray()
            for chunk in response.iter_bytes():
                data.extend(chunk)
                if len(data) > MAX_BYTES:
                    raise FeedError("calendar.feed_too_large")
            return bytes(data)
    except httpx.HTTPError as exc:
        logger.info("Kalender-Abo %s nicht erreichbar: %s", host_of(url), type(exc).__name__)
        raise FeedError("calendar.feed_unreachable") from exc


@dataclass(frozen=True)
class Feed:
    name: str | None
    events: list[dict]


def _text(component, key: str, max_length: int) -> str | None:
    value = component.get(key)
    return (str(value).strip()[:max_length] or None) if value is not None else None


def occurrence_key(value: dt.date | dt.datetime, tz: ZoneInfo) -> str:
    """Kennung eines Vorkommens: ursprünglicher Beginn (UTC bzw. Datum), wie RECURRENCE-ID."""
    if isinstance(value, dt.datetime):
        value = value if value.tzinfo else value.replace(tzinfo=tz)
        return value.astimezone(dt.UTC).strftime("%Y%m%dT%H%M%SZ")
    return value.isoformat()


def _event(component, recurring_uids: set[str], tz: ZoneInfo) -> dict | None:
    if str(component.get("STATUS", "")).upper() == "CANCELLED":
        return None
    start_prop, end_prop = component.get("DTSTART"), component.get("DTEND")
    if start_prop is None:
        return None
    start, end = start_prop.dt, end_prop.dt if end_prop is not None else start_prop.dt
    uid = str(component.get("UID") or "").strip()
    # Geänderte Einzeltermine behalten die Kennung ihres ursprünglichen Vorkommens.
    rid = component.get("RECURRENCE-ID")
    key = occurrence_key(rid.dt if rid is not None else start, tz)
    fields: dict = {
        "ical_uid": uid[:1024] or None,
        "recurring": uid in recurring_uids,
        "title": _text(component, "SUMMARY", calendar_sync.TITLE_MAX_LENGTH),
        "location": _text(component, "LOCATION", calendar_sync.TITLE_MAX_LENGTH),
        "description": calendar_sync.plain_text(
            str(component.get("DESCRIPTION")) if component.get("DESCRIPTION") else None,
            calendar_sync.DESCRIPTION_MAX_LENGTH,
        ),
        "color_id": None,
    }
    if isinstance(start, dt.datetime):
        if not isinstance(end, dt.datetime):
            end = start
        # Ohne Zeitzone („floating“) gilt die Uhrzeit in der Zeitzone der Familie.
        start = start if start.tzinfo else start.replace(tzinfo=tz)
        end = end if end.tzinfo else end.replace(tzinfo=tz)
        end = max(end, start)
        return {
            **fields,
            "external_id": f"{uid}/{key}"[:1024],
            "all_day": False,
            "start_at": start,
            "end_at": end,
        }
    end_date = end if isinstance(end, dt.date) and not isinstance(end, dt.datetime) else start
    # Das Ende ist exklusiv; mindestens ein Tag.
    end_date = max(end_date, start + dt.timedelta(days=1))
    return {
        **fields,
        "external_id": f"{uid}/{key}"[:1024],
        "all_day": True,
        "start_date": start,
        "end_date": end_date,
    }


def events_in(calendar, window: tuple[dt.date, dt.date], tz: ZoneInfo) -> list[dict]:
    """Termine eines VCALENDAR im Zeitraum (Start inklusiv, Ende exklusiv), Serien aufgelöst.

    `external_id` ist `UID/Vorkommen` (siehe occurrence_key); Fehler gehen an den Aufrufer.
    """
    recurring_uids = {
        str(event.get("UID"))
        for event in calendar.walk("VEVENT")
        if "RRULE" in event or "RDATE" in event or "RECURRENCE-ID" in event
    }
    start = dt.datetime.combine(window[0], dt.time(), tzinfo=tz)
    end = dt.datetime.combine(window[1], dt.time(), tzinfo=tz)
    events: dict[str, dict] = {}
    for component in recurring_ical_events.of(calendar).between(start, end):
        event = _event(component, recurring_uids, tz)
        if event is not None:
            events[event["external_id"]] = event
    return list(events.values())


def parse(data: bytes, window: tuple[dt.date, dt.date], tz: ZoneInfo) -> Feed:
    """Termine im Zeitraum (Start inklusiv, Ende exklusiv); `calendar.feed_invalid` bei Unsinn."""
    try:
        calendar = icalendar.Calendar.from_ical(data)
        events = events_in(calendar, window, tz)
    except Exception as exc:  # noqa: BLE001 – fremde Dateien, jeder Fehler heißt „unlesbar“
        logger.info("Kalender-Abo nicht lesbar: %s", type(exc).__name__)
        raise FeedError("calendar.feed_invalid") from exc
    name = calendar.get("X-WR-CALNAME")
    title = str(name).strip()[:255] if name else ""
    return Feed(name=title or None, events=events)
