"""Stundenplan je Kind: die Woche eines als Stundenplan markierten Kalenders (z. B. aus Untis).

Stundenpläne erscheinen nicht im Familienkalender, sondern nur hier. Die Seite ist für das Kind am
Display gedacht, deshalb ohne Eltern-PIN und mit Symbolen zu den Fächern (Symbole für Termine).
"""

import datetime as dt
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Query, status
from pydantic import BaseModel

from app.api.calendar_week import MAX_WEEK_OFFSET, _merged_events
from app.auth import CurrentSession, DbSession, get_family
from app.calendar_sync import local_midnight
from app.errors import ApiError
from app.event_symbols import SymbolMatcher
from app.models import FamilyMember
from app.today import family_now

router = APIRouter(prefix="/timetable", tags=["timetable"])


class LessonOut(BaseModel):
    key: str
    title: str | None
    location: str | None
    all_day: bool
    # Ganztägig: Datum (Ende exklusiv); sonst Zeitpunkt mit Zeitzone.
    start: dt.date | dt.datetime
    end: dt.date | dt.datetime
    # Symbol zum Fach (Symbole für Termine), sonst None.
    icon: str | None


class TimetableDayOut(BaseModel):
    date: dt.date
    lessons: list[LessonOut]


class TimetableOut(BaseModel):
    member_id: int
    start: dt.date
    today: dt.date
    timezone: str
    # Montag bis Sonntag; das Frontend zeigt das Wochenende nur, wenn dort etwas steht.
    days: list[TimetableDayOut]


@router.get("/{member_id}")
def timetable(
    member_id: int,
    _: CurrentSession,
    db: DbSession,
    offset: Annotated[int, Query(ge=-MAX_WEEK_OFFSET, le=MAX_WEEK_OFFSET)] = 0,
) -> TimetableOut:
    if db.get(FamilyMember, member_id) is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "member.not_found")
    family = get_family(db)
    tz = ZoneInfo(family.timezone)
    today = family_now(family).date()
    start = today - dt.timedelta(days=today.weekday()) + dt.timedelta(weeks=offset)
    end = start + dt.timedelta(days=7)
    merged = _merged_events(
        db, start, end, local_midnight(start, tz), local_midnight(end, tz), timetable=True
    )
    matcher = SymbolMatcher(family.event_symbols)
    days: dict[dt.date, list[LessonOut]] = {
        start + dt.timedelta(days=index): [] for index in range(7)
    }
    for entry in merged:
        if member_id not in entry.member_ids:
            continue
        event = entry.event
        if event.all_day:
            first, last = event.start_date, event.end_date - dt.timedelta(days=1)
        else:
            first = event.start_at.astimezone(tz).date()
            last = max(first, (event.end_at - dt.timedelta(microseconds=1)).astimezone(tz).date())
        lesson = LessonOut(
            key=f"{event.id}",
            title=event.title,
            location=event.location,
            all_day=event.all_day,
            start=event.start_date if event.all_day else event.start_at,
            end=event.end_date if event.all_day else event.end_at,
            icon=matcher.icon_for(event.title),
        )
        day = max(first, start)
        while day <= min(last, end - dt.timedelta(days=1)):
            days[day].append(lesson)
            day += dt.timedelta(days=1)
    for lessons in days.values():
        lessons.sort(
            key=lambda lesson: (
                not lesson.all_day,
                lesson.start
                if isinstance(lesson.start, dt.datetime)
                else dt.datetime.min.replace(tzinfo=dt.UTC),
                (lesson.title or "").lower(),
            )
        )
    return TimetableOut(
        member_id=member_id,
        start=start,
        today=today,
        timezone=family.timezone,
        days=[TimetableDayOut(date=day, lessons=lessons) for day, lessons in days.items()],
    )
