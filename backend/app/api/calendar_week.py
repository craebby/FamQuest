"""Termine einer Woche für die Kalenderansicht am Display (Montag bis Sonntag).

Die Tage werden in der Zeitzone der Familie gebildet. Steht derselbe Termin in mehreren
Kalendern (z. B. eine Einladung an beide Eltern), erscheint er einmal mit allen Personen.
Ganztägige Termine, die nur die angezeigten Ferien oder Feiertage wiederholen (z. B.
„Herbstferien 2026“ aus einem privaten Kalender), fallen an diesen Tagen weg.
"""

import datetime as dt
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import Select, and_, or_, select

from app.auth import CurrentSession, DbSession, get_family
from app.calendar_colors import ColorRules
from app.calendar_sync import local_midnight
from app.event_symbols import SymbolMatcher
from app.holidays import Holiday, holidays_between, repeats_holiday
from app.models import Calendar, CalendarConnection, CalendarEvent, Family, FamilyMember
from app.today import family_now

router = APIRouter(prefix="/calendar", tags=["calendar"])

# So weit lässt sich vor- und zurückblättern (die Synchronisation lädt ohnehin weniger).
MAX_WEEK_OFFSET = 52
# Rollen, mit denen ein Konto Termine eines Kalenders ändern darf.
WRITE_ROLES = ("owner", "writer")
# Die Startseite zeigt die nächsten Termine aus diesem Zeitraum (ab heute).
UPCOMING_DAYS = 14
MAX_UPCOMING = 20


class WeekEventOut(BaseModel):
    # Stabiler Schlüssel für das Frontend (mehrere Kalender können einen Termin teilen).
    key: str
    title: str | None
    location: str | None
    description: str | None
    # Namen der Kalender, aus denen der Termin stammt.
    calendars: list[str]
    all_day: bool
    # Ganztägig: Datum (Ende exklusiv); sonst Zeitpunkt mit Zeitzone.
    start: dt.date | dt.datetime
    end: dt.date | dt.datetime
    member_ids: list[int]
    # Gehört (auch) der ganzen Familie.
    family: bool
    # Vorkommen einer Serie: Ändern und Löschen betrifft nur dieses eine.
    recurring: bool
    # FamQuest darf den Termin ändern und löschen.
    editable: bool
    # Wem der Termin per Farbe gehören kann (None = Familie); leer, wenn das keine Rolle spielt.
    person_choices: list[int | None]
    # Symbol zum Titel (siehe app/event_symbols.py), falls eine der Personen Symbole bekommt.
    icon: str | None
    # Begann vor diesem Tag bzw. geht über ihn hinaus.
    continues_before: bool
    continues_after: bool


class HolidayOut(BaseModel):
    kind: Literal["public", "school"]
    name: str


class WeekDayOut(BaseModel):
    date: dt.date
    # Feiertage und Schulferien an diesem Tag (falls im Elternbereich eingeschaltet).
    holidays: list[HolidayOut]
    events: list[WeekEventOut]


class WritableCalendarOut(BaseModel):
    id: int
    name: str
    # None = gehört der ganzen Familie.
    member_id: int | None
    # Wem ein neuer Termin per Farbe gehören kann (None = Familie); sonst leer.
    person_choices: list[int | None]


class WeekOut(BaseModel):
    start: dt.date
    today: dt.date
    timezone: str
    family_color: str
    # Mindestens ein angezeigter Kalender wird gerade nicht aktualisiert.
    problem: bool
    # Kalender, in denen neue Termine angelegt werden können.
    writable_calendars: list[WritableCalendarOut]
    days: list[WeekDayOut]


class UpcomingEventOut(WeekEventOut):
    # Tag, unter dem der Termin steht: sein erster Tag, bei laufenden Terminen heute.
    day: dt.date


class UpcomingOut(BaseModel):
    today: dt.date
    timezone: str
    family_color: str
    problem: bool
    # Feiertage und Schulferien heute.
    holidays: list[HolidayOut]
    events: list[UpcomingEventOut]


class _People:
    """Reihenfolge der Personen und wessen Termine Symbole bekommen."""

    def __init__(self, db: DbSession, rules: list[dict] | None) -> None:
        members = db.execute(
            select(FamilyMember.id, FamilyMember.event_symbols).order_by(
                FamilyMember.position, FamilyMember.id
            )
        ).all()
        # Reihenfolge, nach der die Avatare eines Termins sortiert werden.
        self.positions = {member_id: index for index, (member_id, _) in enumerate(members)}
        self.with_symbols = {member_id for member_id, symbols in members if symbols}
        self.matcher = SymbolMatcher(rules)

    def icon_for(self, entry: "_Merged") -> str | None:
        # Familientermine zählen für alle, also auch für jemanden mit Symbolen.
        wanted = (entry.family and self.with_symbols) or entry.member_ids & self.with_symbols
        return self.matcher.icon_for(entry.event.title) if wanted else None


class _Merged:
    """Ein Termin, ggf. aus mehreren Kalendern zusammengeführt."""

    def __init__(self, event: CalendarEvent) -> None:
        self.event = event
        self.member_ids: set[int] = set()
        self.family = False
        self.editable = False
        self.person_choices: list[int | None] = []
        self.calendars: list[str] = []


@router.get("/week")
def week(
    _: CurrentSession,
    db: DbSession,
    offset: Annotated[int, Query(ge=-MAX_WEEK_OFFSET, le=MAX_WEEK_OFFSET)] = 0,
    # Sprache des Geräts für die Namen der Feiertage; Standard ist die der Familie.
    lang: Annotated[str | None, Query(pattern=r"^[a-z]{2}$")] = None,
) -> WeekOut:
    family = get_family(db)
    tz = ZoneInfo(family.timezone)
    today = family_now(family).date()
    start = today - dt.timedelta(days=today.weekday()) + dt.timedelta(weeks=offset)
    end = start + dt.timedelta(days=7)
    range_start, range_end = local_midnight(start, tz), local_midnight(end, tz)

    merged = _merged_events(db, start, end, range_start, range_end)
    people = _People(db, family.event_symbols)
    rules = ColorRules(db)
    holidays = holidays_between(db, family, start, end, lang or family.default_language)
    known = _holiday_names(db, family, start, end)
    days = []
    for index in range(7):
        day = start + dt.timedelta(days=index)
        day_start, day_end = local_midnight(day, tz), local_midnight(day + dt.timedelta(days=1), tz)
        events = []
        for entry in merged:
            out = _event_on_day(entry, day, day_start, day_end, people)
            if out is not None and not _repeats_holiday(out, day, known):
                events.append(out)
        # Ganztägige zuerst, dann nach Beginn.
        events.sort(
            key=lambda e: (
                not (e.all_day or (e.continues_before and e.continues_after)),
                e.start if isinstance(e.start, dt.datetime) else day_start,
                (e.title or "").lower(),
            )
        )
        days.append(
            WeekDayOut(
                date=day,
                holidays=[
                    HolidayOut(kind=h.kind, name=h.name) for h in holidays if h.start <= day < h.end
                ],
                events=events,
            )
        )

    return WeekOut(
        start=start,
        today=today,
        timezone=family.timezone,
        family_color=family.calendar_color,
        problem=_has_problem(db),
        writable_calendars=[
            WritableCalendarOut(
                id=c.id, name=c.name, member_id=c.member_id, person_choices=rules.choices(c)
            )
            for c in db.scalars(writable_calendars().order_by(Calendar.name, Calendar.id))
        ],
        days=days,
    )


@router.get("/upcoming")
def upcoming(
    _: CurrentSession,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=MAX_UPCOMING)] = 5,
    lang: Annotated[str | None, Query(pattern=r"^[a-z]{2}$")] = None,
) -> UpcomingOut:
    """Die nächsten Termine für die Startseite: laufende und kommende, vorbei ist vorbei."""
    family = get_family(db)
    tz = ZoneInfo(family.timezone)
    now = family_now(family)
    today = now.date()
    end = today + dt.timedelta(days=UPCOMING_DAYS)

    people = _People(db, family.event_symbols)
    known = _holiday_names(db, family, today, end)
    found = []
    for entry in _merged_events(db, today, end, now, local_midnight(end, tz)):
        event = entry.event
        first = event.start_date if event.all_day else event.start_at.astimezone(tz).date()
        day = max(first, today)
        day_start, day_end = local_midnight(day, tz), local_midnight(day + dt.timedelta(days=1), tz)
        out = _event_on_day(entry, day, day_start, day_end, people)
        if out is None or _repeats_holiday(out, day, known):
            continue
        whole_day = out.all_day or (out.continues_before and out.continues_after)
        start = out.start if isinstance(out.start, dt.datetime) else day_start
        order = (day, not whole_day, start, (out.title or "").lower())
        found.append((order, UpcomingEventOut(**out.model_dump(), day=day)))
    found.sort(key=lambda item: item[0])

    holidays = holidays_between(
        db, family, today, today + dt.timedelta(days=1), lang or family.default_language
    )
    return UpcomingOut(
        today=today,
        timezone=family.timezone,
        family_color=family.calendar_color,
        problem=_has_problem(db),
        holidays=[HolidayOut(kind=h.kind, name=h.name) for h in holidays],
        events=[event for _, event in found[:limit]],
    )


def writable_calendars() -> Select[tuple[Calendar]]:
    """Angezeigte Kalender, in die FamQuest schreiben darf (Stundenpläne nicht)."""
    return (
        select(Calendar)
        .join(CalendarConnection)
        .where(
            Calendar.selected,
            ~Calendar.timetable,
            Calendar.access_role.in_(WRITE_ROLES),
            CalendarConnection.can_write,
            CalendarConnection.status == "ok",
        )
    )


def _holiday_names(db: DbSession, family: Family, start: dt.date, end: dt.date) -> list[Holiday]:
    """Angezeigte Ferien und Feiertage in beiden Sprachen; damit werden eigene Termine erkannt,
    die sie wiederholen, egal in welcher Sprache sie heißen."""
    return [h for lang in ("de", "en") for h in holidays_between(db, family, start, end, lang)]


def _repeats_holiday(out: WeekEventOut, day: dt.date, holidays: list[Holiday]) -> bool:
    """Ganztägiger Termin, der nur die Ferien oder einen Feiertag des Tages wiederholt."""
    whole_day = out.all_day or (out.continues_before and out.continues_after)
    names = {h.name for h in holidays if h.start <= day < h.end}
    return whole_day and repeats_holiday(out.title, names)


def _merged_events(
    db: DbSession,
    start: dt.date,
    end: dt.date,
    range_start: dt.datetime,
    range_end: dt.datetime,
    timetable: bool = False,
) -> list[_Merged]:
    """Termine ausgewählter Kalender, die in den Zeitraum fallen; doppelte zusammengeführt.

    Stundenpläne erscheinen nur auf ihrer eigenen Seite (`timetable=True`), nicht im Kalender.

    Ganztägige zählen nach Datum (`start` bis `end` exklusiv), andere nach Zeitpunkt. Die Person
    ergibt sich aus Kalender und Farbe, ausgeblendete Farben fehlen.
    """
    rows = db.execute(
        select(CalendarEvent, Calendar)
        .join(Calendar, CalendarEvent.calendar_id == Calendar.id)
        .where(
            Calendar.selected,
            Calendar.timetable.is_(timetable),
            or_(
                and_(
                    CalendarEvent.all_day,
                    CalendarEvent.start_date < end,
                    CalendarEvent.end_date > start,
                ),
                and_(
                    ~CalendarEvent.all_day,
                    CalendarEvent.start_at < range_end,
                    # Termine ohne Dauer zählen zu dem Tag, an dem sie beginnen.
                    or_(CalendarEvent.end_at > range_start, CalendarEvent.start_at >= range_start),
                ),
            ),
        )
        .order_by(CalendarEvent.id)
    ).all()

    writable = set(db.scalars(writable_calendars().with_only_columns(Calendar.id)))
    rules = ColorRules(db)
    merged: dict[tuple, _Merged] = {}
    for event, calendar in rows:
        if rules.hidden(calendar.id, event.color_id):
            continue
        times = (
            (event.start_date, event.end_date) if event.all_day else (event.start_at, event.end_at)
        )
        key = (event.ical_uid or f"event:{event.id}", event.all_day, *times)
        entry = merged.setdefault(key, _Merged(event))
        if calendar.id in writable:
            entry.editable = True
            entry.person_choices = entry.person_choices or rules.choices(calendar)
        member_id = rules.member(calendar, event.color_id)
        if member_id is None:
            entry.family = True
        else:
            entry.member_ids.add(member_id)
        if calendar.name not in entry.calendars:
            entry.calendars.append(calendar.name)
        # Aus mehreren Kalendern die ausführlichste Fassung zeigen.
        if (entry.event.title is None and event.title) or (
            entry.event.description is None and event.description
        ):
            entry.event = event
    return list(merged.values())


def _event_on_day(
    entry: _Merged,
    day: dt.date,
    day_start: dt.datetime,
    day_end: dt.datetime,
    people: _People,
) -> WeekEventOut | None:
    event = entry.event
    if event.all_day:
        if not (event.start_date <= day < event.end_date):
            return None
        start, end = event.start_date, event.end_date
        before = event.start_date < day
        after = event.end_date > day + dt.timedelta(days=1)
    else:
        overlaps = event.start_at < day_end and (
            event.end_at > day_start or event.start_at >= day_start
        )
        if not overlaps:
            return None
        start, end = event.start_at, event.end_at
        before = event.start_at < day_start
        after = event.end_at > day_end
    return WeekEventOut(
        key=f"{event.id}",
        title=event.title,
        location=event.location,
        description=event.description,
        calendars=entry.calendars,
        all_day=event.all_day,
        start=start,
        end=end,
        member_ids=sorted(
            entry.member_ids, key=lambda m: people.positions.get(m, len(people.positions))
        ),
        family=entry.family,
        recurring=event.recurring,
        editable=entry.editable,
        person_choices=entry.person_choices,
        icon=people.icon_for(entry),
        continues_before=before,
        continues_after=after,
    )


def _has_problem(db: DbSession) -> bool:
    return bool(
        db.scalar(
            select(Calendar.id)
            .join(CalendarConnection)
            .where(
                Calendar.selected,
                or_(Calendar.sync_error.is_not(None), CalendarConnection.status != "ok"),
            )
            .limit(1)
        )
    )
