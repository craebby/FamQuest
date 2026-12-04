"""Eine Kalenderwoche für andere Programme: als Bon (Text mit fester Breite und Markup für
Drucker-Apps) und als einfache Liste mit Personennamen, z. B. für Home Assistant.

Termine, Personen und Feiertage kommen aus derselben Quelle wie die Kalenderansicht am Display
(app/api/calendar_week.py): Personen also so, wie sie im Elternbereich je Kalender oder
Terminfarbe zugeordnet sind, „Familie“ als Name der Familie.
"""

import datetime as dt
import textwrap
from dataclasses import dataclass, field
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.calendar_week import WeekEventOut, week
from app.models import Family, FamilyMember

_WEEKDAYS = {
    "de": ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"),
    "en": ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"),
}
_WEEK = {"de": "Woche", "en": "Week"}
_ALL_DAY = {"de": "Ganztägig", "en": "All day"}
_BUSY = {"de": "Beschäftigt", "en": "Busy"}
_FREE = {"de": "frei", "en": "free"}
_UNTIL = {"de": "bis", "en": "until"}
_COUNT = {"de": ("Termin", "Termine"), "en": ("event", "events")}


@dataclass
class PrintEvent:
    title: str
    all_day: bool
    # Uhrzeit in der Zeitzone der Familie; None bei ganztägigen.
    start: dt.time | None
    end: dt.time | None
    # Läuft schon seit einem früheren Tag (dann zählt, wann er heute endet).
    continued: bool
    location: str | None
    people: list[str]
    member_ids: list[int]
    family: bool
    start_at: dt.date | dt.datetime
    end_at: dt.date | dt.datetime


@dataclass
class PrintDay:
    date: dt.date
    holidays: list[str]
    events: list[PrintEvent] = field(default_factory=list)


@dataclass
class PrintWeek:
    start: dt.date
    number: int
    days: list[PrintDay]

    @property
    def count(self) -> int:
        """Zahl der Termine; mehrtägige zählen einmal."""
        return len({(e.title, str(e.start_at), str(e.end_at)) for d in self.days for e in d.events})


def _people(event: WeekEventOut, names: dict[int, str], family: Family) -> list[str]:
    if event.family:
        return [family.name]
    return [names[m] for m in event.member_ids if m in names]


def _event(
    event: WeekEventOut, names: dict[int, str], family: Family, tz: ZoneInfo, lang: str
) -> PrintEvent:
    whole_day = event.all_day or (event.continues_before and event.continues_after)
    start = end = None
    if not whole_day and isinstance(event.start, dt.datetime):
        start = event.start.astimezone(tz).time()
        if isinstance(event.end, dt.datetime):
            end = event.end.astimezone(tz).time()
    return PrintEvent(
        title=event.title or _BUSY[lang],
        all_day=whole_day,
        start=start,
        end=end,
        continued=event.continues_before and not whole_day,
        location=event.location,
        people=_people(event, names, family),
        member_ids=event.member_ids,
        family=event.family,
        start_at=event.start,
        end_at=event.end,
    )


def print_week(
    db: Session, family: Family, offset: int = 0, lang: str = "de", member_id: int | None = None
) -> PrintWeek:
    """Woche Montag bis Sonntag (`offset` 0 = diese); mit `member_id` nur deren Termine und die
    der Familie."""
    data = week(None, db, offset, lang)  # type: ignore[arg-type]
    tz = ZoneInfo(family.timezone)
    names = {
        member_id: name
        for member_id, name in db.execute(select(FamilyMember.id, FamilyMember.name))
    }
    days = []
    for day in data.days:
        events = [
            _event(event, names, family, tz, lang)
            for event in day.events
            if member_id is None or event.family or member_id in event.member_ids
        ]
        days.append(PrintDay(date=day.date, holidays=[h.name for h in day.holidays], events=events))
    return PrintWeek(start=data.start, number=data.start.isocalendar().week, days=days)


def _date(day: dt.date, lang: str, year: bool = False) -> str:
    if lang == "en":
        return f"{day:%b} {day.day}" + (f", {day.year}" if year else "")
    return f"{day:%d.%m.}" + (f"{day.year}" if year else "")


def _range(data: PrintWeek, lang: str) -> str:
    last = data.start + dt.timedelta(days=6)
    return f"{_date(data.start, lang)} - {_date(last, lang, year=True)}"


def _time(value: dt.time) -> str:
    return f"{value:%H:%M}"


def _label(event: PrintEvent) -> str:
    return event.title + (f" ({', '.join(event.people)})" if event.people else "")


def _when(event: PrintEvent, lang: str) -> str:
    """Kurze Zeitangabe für das Markup: „08:00“, „bis 10:00“ oder „Ganztägig“."""
    if event.all_day:
        return _ALL_DAY[lang]
    if event.continued and event.end:
        return f"{_UNTIL[lang]} {_time(event.end)}"
    return _time(event.start) if event.start else ""


def week_markup(data: PrintWeek, lang: str = "de") -> str:
    """Bon im Markup der Drucker-Apps: `# Woche`, je Tag `## Montag, 30.11.`, `- 08:00 Termin`."""
    lines = [f"# {_WEEK[lang]} {data.number}", f"> {_range(data, lang)}"]
    for day in data.days:
        lines.append(f"## {_WEEKDAYS[lang][day.date.weekday()]}, {_date(day.date, lang)}")
        lines += [f"> {name}" for name in day.holidays]
        if not day.events:
            lines.append(f"> {_FREE[lang]}")
        for event in day.events:
            when = _when(event, lang) + (":" if event.all_day else "")
            lines.append(f"- {when} {_label(event)}")
    lines.append("---")
    return "\n".join(lines)


def _center(text: str, width: int) -> str:
    return text[:width].center(width).rstrip()


def week_text(family: Family, data: PrintWeek, width: int = 32, lang: str = "de") -> str:
    """Bon mit fester Zeichenbreite: Kopf, je Tag eine Überschrift, Termine mit Uhrzeit vorn
    (ganztägige mit „*“), Personen in Klammern, lange Zeilen eingerückt umbrochen."""
    lines = [
        "=" * width,
        _center(family.name, width),
        _center(f"{_WEEK[lang]} {data.number}: {_range(data, lang)}", width),
        "=" * width,
    ]
    indent = " " * 6
    for day in data.days:
        heading = f"{_WEEKDAYS[lang][day.date.weekday()]} {_date(day.date, lang)}"
        lines += ["", heading.upper()[:width]]
        lines += [("  " + name)[:width] for name in day.holidays]
        if not day.events:
            lines.append(indent + _FREE[lang])
        for event in day.events:
            if event.all_day:
                head = "*"
            elif event.continued and event.end:
                head = "-" + _time(event.end)
            else:
                head = _time(event.start) if event.start else ""
            lines += textwrap.wrap(
                _label(event),
                width=width,
                initial_indent=head.ljust(len(indent)),
                subsequent_indent=indent,
                break_long_words=True,
            )
    one, many = _COUNT[lang]
    lines += ["", "-" * width, f"{data.count} {one if data.count == 1 else many}", ""]
    if any(event.all_day for day in data.days for event in day.events):
        lines.insert(-2, f"* = {_ALL_DAY[lang]}")
    return "\n".join(lines)
