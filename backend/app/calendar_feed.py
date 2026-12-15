"""Kalender-Abo (iCalendar/ICS) für andere Programme, z. B. „Remote Calendar“ in Home Assistant.

Enthält die Termine der ausgewählten Kalender im geladenen Zeitraum, mit den Personen, wie sie in
FamQuest zugeordnet sind: im Titel in Klammern („Turnen (Lena)“) und als CATEGORIES. Mit
`member_id` nur die Termine dieser Person und der Familie, so bekommt jede Person in Home
Assistant ihren eigenen Kalender.
"""

import datetime as dt
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.calendar_week import _merged_events
from app.calendar_sync import local_midnight
from app.models import Family, FamilyMember
from app.today import family_now

# Zeitraum des Abos: etwas Vergangenheit, sonst so weit, wie die Synchronisation lädt.
DAYS_BEFORE = 28
DAYS_AFTER = 26 * 7

_BUSY = {"de": "Beschäftigt", "en": "Busy"}


def _escape(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def _fold(line: str) -> list[str]:
    """Zeilen nach RFC 5545 bei 75 Bytes umbrechen (Fortsetzung beginnt mit Leerzeichen)."""
    out, current = [], ""
    for char in line:
        limit = 75 if not out else 74
        if len((current + char).encode()) > limit:
            out.append(current)
            current = char
        else:
            current += char
    out.append(current)
    return [out[0]] + [" " + part for part in out[1:]]


def _utc(value: dt.datetime) -> str:
    return value.astimezone(dt.UTC).strftime("%Y%m%dT%H%M%SZ")


def calendar_ics(db: Session, family: Family, lang: str, member_id: int | None = None) -> str:
    tz = ZoneInfo(family.timezone)
    today = family_now(family).date()
    start, end = today - dt.timedelta(days=DAYS_BEFORE), today + dt.timedelta(days=DAYS_AFTER)
    # Namen in der Reihenfolge der Familie (wie die Avatare am Display).
    names = {
        member_id: name
        for member_id, name in db.execute(
            select(FamilyMember.id, FamilyMember.name).order_by(
                FamilyMember.position, FamilyMember.id
            )
        )
    }
    title = family.name if member_id is None else f"{family.name}: {names.get(member_id, '')}"
    stamp = _utc(dt.datetime.now(dt.UTC))

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//FamQuest//Kalender//DE",
        "CALSCALE:GREGORIAN",
        f"X-WR-CALNAME:{_escape(title)}",
        f"X-WR-TIMEZONE:{family.timezone}",
    ]
    merged = _merged_events(db, start, end, local_midnight(start, tz), local_midnight(end, tz))
    for entry in merged:
        if member_id is not None and not entry.family and member_id not in entry.member_ids:
            continue
        event = entry.event
        people = (
            [family.name]
            if entry.family
            else [name for m, name in names.items() if m in entry.member_ids]
        )
        summary = (event.title or _BUSY[lang]) + (f" ({', '.join(people)})" if people else "")
        lines += ["BEGIN:VEVENT", f"UID:famquest-{event.id}@famquest", f"DTSTAMP:{stamp}"]
        if event.all_day:
            lines += [
                f"DTSTART;VALUE=DATE:{event.start_date:%Y%m%d}",
                f"DTEND;VALUE=DATE:{event.end_date:%Y%m%d}",
            ]
        else:
            lines += [f"DTSTART:{_utc(event.start_at)}", f"DTEND:{_utc(event.end_at)}"]
        lines.append(f"SUMMARY:{_escape(summary)}")
        if event.location:
            lines.append(f"LOCATION:{_escape(event.location)}")
        if event.description:
            lines.append(f"DESCRIPTION:{_escape(event.description)}")
        if people:
            lines.append("CATEGORIES:" + ",".join(_escape(p) for p in people))
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(folded for line in lines for folded in _fold(line)) + "\r\n"
