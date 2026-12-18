"""Termine anlegen, ändern und löschen, nur hinter der Eltern-PIN.

Die Änderung geht zuerst an Google bzw. den CalDAV-Server (iCloud) und landet dann gleich in der
eigenen Tabelle, damit sie sofort sichtbar ist (CalDAV-Kalender werden dazu neu geladen); die
nächste Synchronisation gleicht alles Übrige ab. Steht ein Termin in mehreren Kalendern (z. B.
Einladung an beide Eltern), wird er überall geändert, wo FamQuest schreiben darf. Bei Serien gilt
alles nur für das eine Vorkommen. Unterscheidet ein Kalender die Personen über Farben, wird die
gewählte Person als Farbe zurückgeschrieben.
"""

import datetime as dt
from collections.abc import Callable
from typing import Annotated, Self
from zoneinfo import ZoneInfo

from fastapi import APIRouter, status
from pydantic import BaseModel, StringConstraints, model_validator
from pydantic_core import PydanticCustomError
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app import caldav, google
from app.api.calendar_week import writable_calendars
from app.auth import DbSession, ParentSession, get_family, utcnow
from app.calendar_colors import ColorRules
from app.calendar_sync import (
    DESCRIPTION_MAX_LENGTH,
    TITLE_MAX_LENGTH,
    parse_event,
    sync_caldav_calendar,
    window_for,
)
from app.demo_mode import NotInDemo
from app.errors import ApiError
from app.logs import logger
from app.models import Calendar, CalendarConnection, CalendarEvent

router = APIRouter(prefix="/calendar", tags=["calendar"])


class EventIn(BaseModel):
    title: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=TITLE_MAX_LENGTH)
    ]
    location: (
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=TITLE_MAX_LENGTH)] | None
    ) = None
    description: (
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=DESCRIPTION_MAX_LENGTH)]
        | None
    ) = None
    all_day: bool
    start_date: dt.date
    # Letzter Tag des Termins, also inklusiv (anders als bei Google).
    end_date: dt.date
    # Uhrzeiten in der Zeitzone der Familie; bei ganztägigen Terminen ohne Bedeutung.
    start_time: dt.time | None = None
    end_time: dt.time | None = None
    # Wem der Termin gehört (None = Familie), siehe app.calendar_colors. Fehlt das Feld, bleibt
    # die Farbe, wie sie ist.
    member_id: int | None = None

    @model_validator(mode="after")
    def check_times(self) -> Self:
        if self.all_day:
            valid = self.end_date >= self.start_date
        else:
            valid = (
                self.start_time is not None
                and self.end_time is not None
                and (self.end_date, self.end_time) >= (self.start_date, self.start_time)
            )
        if not valid:
            raise PydanticCustomError("validation.invalid_event_times", "invalid event times")
        return self

    def google_times(self, tz: ZoneInfo) -> dict[str, dict]:
        """Beginn und Ende im Format von Google."""
        if self.all_day:
            end = self.end_date + dt.timedelta(days=1)
            return {
                "start": {"date": self.start_date.isoformat()},
                "end": {"date": end.isoformat()},
            }

        def moment(day: dt.date, time: dt.time | None) -> dict:
            value = dt.datetime.combine(day, time, tzinfo=tz)
            return {"dateTime": value.isoformat(), "timeZone": tz.key}

        return {
            "start": moment(self.start_date, self.start_time),
            "end": moment(self.end_date, self.end_time),
        }

    def caldav_data(self, tz: ZoneInfo) -> caldav.EventData:
        if self.all_day:
            start: dt.date | dt.datetime = self.start_date
            end: dt.date | dt.datetime = self.end_date + dt.timedelta(days=1)
        else:
            start = dt.datetime.combine(self.start_date, self.start_time, tzinfo=tz)
            end = dt.datetime.combine(self.end_date, self.end_time, tzinfo=tz)
        return caldav.EventData(
            title=self.title,
            location=self.location or None,
            description=self.description or None,
            all_day=self.all_day,
            start=start,
            end=end,
        )

    def same_times_as(self, event: CalendarEvent, tz: ZoneInfo) -> bool:
        if self.all_day != event.all_day:
            return False
        if self.all_day:
            return (event.start_date, event.end_date) == (
                self.start_date,
                self.end_date + dt.timedelta(days=1),
            )
        return (event.start_at, event.end_at) == (
            dt.datetime.combine(self.start_date, self.start_time, tzinfo=tz),
            dt.datetime.combine(self.end_date, self.end_time, tzinfo=tz),
        )


class EventCreate(EventIn):
    calendar_id: int


def _changes(event: CalendarEvent, body: EventIn, tz: ZoneInfo) -> dict:
    """Nur was sich geändert hat: Beschreibungen speichert FamQuest gekürzt und ohne HTML, ein
    unveränderter Text darf das Original bei Google nicht überschreiben."""
    changes: dict = {}
    if body.title != event.title:
        changes["summary"] = body.title
    if (body.location or None) != event.location:
        changes["location"] = body.location or None
    if (body.description or None) != event.description:
        changes["description"] = body.description or None
    if not body.same_times_as(event, tz):
        # PATCH führt verschachtelte Felder zusammen, die alte Zeitart muss also weg.
        empty = {"date": None, "dateTime": None, "timeZone": None}
        for key, value in body.google_times(tz).items():
            changes[key] = {**empty, **value}
    return changes


def _copies(db: DbSession, event_id: int) -> tuple[list[CalendarEvent], list[CalendarEvent]]:
    """Alle angezeigten Kopien eines Termins und davon die, in die FamQuest schreiben darf."""
    event = db.get(CalendarEvent, event_id)
    if event is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "calendar.event_not_found")
    copies = [event]
    if event.ical_uid:
        copies = db.scalars(
            select(CalendarEvent)
            .join(Calendar)
            .where(
                Calendar.selected,
                CalendarEvent.ical_uid == event.ical_uid,
                CalendarEvent.all_day == event.all_day,
                CalendarEvent.start_date.is_not_distinct_from(event.start_date),
                CalendarEvent.end_date.is_not_distinct_from(event.end_date),
                CalendarEvent.start_at.is_not_distinct_from(event.start_at),
                CalendarEvent.end_at.is_not_distinct_from(event.end_at),
            )
            .order_by(CalendarEvent.id)
        ).all()
    writable = set(db.scalars(writable_calendars().with_only_columns(Calendar.id)))
    allowed = [copy for copy in copies if copy.calendar_id in writable]
    if not allowed:
        raise ApiError(status.HTTP_403_FORBIDDEN, "calendar.event_read_only")
    return list(copies), allowed


def _is_caldav(calendar: Calendar) -> bool:
    return calendar.connection.provider == caldav.PROVIDER


def _reload_caldav(db: DbSession, calendars: list[Calendar], tz: ZoneInfo) -> None:
    """Nach einer Änderung bei CalDAV die Kalender gleich neu laden, damit sie sofort stimmt."""
    now = utcnow()
    window = window_for(now.astimezone(tz).date())
    for calendar in calendars:
        try:
            account = caldav.Account.of(calendar.connection)
            sync_caldav_calendar(db, calendar, account, window, tz, now, force=True)
        except caldav.CalDavError:
            db.rollback()
            logger.info("CalDAV-Kalender %s nach Änderung nicht neu geladen", calendar.id)


def _at_caldav(
    db: DbSession,
    copies: list[CalendarEvent],
    action: Callable[[caldav.Account, CalendarEvent], None],
) -> tuple[list[CalendarEvent], caldav.CalDavError | None]:
    done, failure = [], None
    for copy in copies:
        calendar = db.get(Calendar, copy.calendar_id)
        try:
            action(caldav.Account.of(calendar.connection), copy)
        except caldav.CalDavError as exc:
            failure = failure or exc
        else:
            done.append(copy)
    return done, failure


def _token(db: DbSession, calendar: Calendar) -> str:
    return google.access_token(db, db.get(CalendarConnection, calendar.connection_id), utcnow())


def _at_google(
    db: DbSession,
    copies: list[CalendarEvent],
    action: Callable[[str, Calendar, CalendarEvent], dict | None],
) -> list[tuple[CalendarEvent, dict | None]]:
    """Führt die Änderung je Kopie aus. Sie gilt als gescheitert, wenn keine Kopie klappt: Bei
    Einladungen darf nur die einladende Person ändern, und die Änderung erreicht alle Gäste."""
    done = []
    failure = None
    for copy in copies:
        calendar = db.get(Calendar, copy.calendar_id)
        try:
            result = action(_token(db, calendar), calendar, copy)
        except google.GoogleError as exc:
            failure = failure or exc
        else:
            done.append((copy, result))
    if not done:
        raise ApiError(status.HTTP_502_BAD_GATEWAY, failure.code)
    return done


@router.post("/events", status_code=status.HTTP_204_NO_CONTENT, dependencies=[NotInDemo])
def create_event(body: EventCreate, _: ParentSession, db: DbSession) -> None:
    calendar = db.scalars(writable_calendars().where(Calendar.id == body.calendar_id)).first()
    if calendar is None:
        raise ApiError(status.HTTP_403_FORBIDDEN, "calendar.event_read_only")

    tz = ZoneInfo(get_family(db).timezone)
    if _is_caldav(calendar):
        try:
            account = caldav.Account.of(calendar.connection)
            caldav.create(account, calendar.external_id, body.caldav_data(tz), utcnow())
        except caldav.CalDavError as exc:
            raise ApiError(status.HTTP_502_BAD_GATEWAY, exc.code) from exc
        _reload_caldav(db, [calendar], tz)
        logger.info("Termin in Kalender %s angelegt", calendar.id)
        return

    request = {
        "summary": body.title,
        **body.google_times(tz),
    }
    if "member_id" in body.model_fields_set:
        request.update(ColorRules(db).color_change(calendar, None, body.member_id))
    if body.location:
        request["location"] = body.location
    if body.description:
        request["description"] = body.description
    try:
        created = google.create_event(_token(db, calendar), calendar.external_id, request)
    except google.GoogleError as exc:
        raise ApiError(status.HTTP_502_BAD_GATEWAY, exc.code) from exc

    fields = parse_event(created)
    if fields:
        # Die Synchronisation kann den neuen Termin schon geladen haben.
        db.execute(
            insert(CalendarEvent).values(calendar_id=calendar.id, **fields).on_conflict_do_nothing()
        )
    db.commit()
    logger.info("Termin in Kalender %s angelegt", calendar.id)


@router.put("/events/{event_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[NotInDemo])
def update_event(event_id: int, body: EventIn, _: ParentSession, db: DbSession) -> None:
    copies, allowed = _copies(db, event_id)
    tz = ZoneInfo(get_family(db).timezone)
    at_caldav = [copy for copy in allowed if _is_caldav(db.get(Calendar, copy.calendar_id))]
    if at_caldav:
        data, now = body.caldav_data(tz), utcnow()
        done_caldav, failure = _at_caldav(
            db,
            at_caldav,
            lambda account, copy: caldav.update(
                account, copy.external_id, copy.recurring, data, tz, now
            ),
        )
        allowed = [copy for copy in allowed if copy not in at_caldav]
        if not done_caldav and not allowed:
            raise ApiError(status.HTTP_502_BAD_GATEWAY, failure.code)
        _reload_caldav(db, [db.get(Calendar, copy.calendar_id) for copy in done_caldav], tz)
        if not allowed:
            logger.info("Termin %s geändert", event_id)
            return
        copies = [copy for copy in copies if copy not in done_caldav]
    shared = _changes(db.get(CalendarEvent, event_id) or allowed[0], body, tz)
    rules = ColorRules(db)
    # Die Farbe gilt je Kalender, die übrigen Änderungen für alle Kopien.
    changes = {copy.id: dict(shared) for copy in allowed}
    if "member_id" in body.model_fields_set:
        for copy in allowed:
            calendar = db.get(Calendar, copy.calendar_id)
            changes[copy.id].update(rules.color_change(calendar, copy.color_id, body.member_id))
    pending = [copy for copy in allowed if changes[copy.id]]
    if not pending:
        return
    done = _at_google(
        db,
        pending,
        lambda token, calendar, copy: google.update_event(
            token, calendar.external_id, copy.external_id, changes[copy.id]
        ),
    )

    fields = parse_event(done[0][1] or {})
    if fields:
        # Auch Kopien, in die FamQuest nicht schreibt: Sonst stünde der Termin bis zur nächsten
        # Synchronisation doppelt da. Die Kennungen und Farben bleiben je Kalender verschieden.
        del fields["external_id"], fields["ical_uid"], fields["color_id"]
        for copy in copies:
            copy.start_date = copy.end_date = copy.start_at = copy.end_at = None
            for name, value in fields.items():
                setattr(copy, name, value)
    for copy, result in done:
        copy.color_id = (result or {}).get("colorId")
    db.commit()
    logger.info("Termin %s geändert", event_id)


@router.delete(
    "/events/{event_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[NotInDemo]
)
def delete_event(event_id: int, _: ParentSession, db: DbSession) -> None:
    allowed = _copies(db, event_id)[1]
    tz = ZoneInfo(get_family(db).timezone)
    at_caldav = [copy for copy in allowed if _is_caldav(db.get(Calendar, copy.calendar_id))]
    if at_caldav:
        done_caldav, failure = _at_caldav(
            db,
            at_caldav,
            lambda account, copy: caldav.delete(account, copy.external_id, copy.recurring, tz),
        )
        allowed = [copy for copy in allowed if copy not in at_caldav]
        if not done_caldav and not allowed:
            raise ApiError(status.HTTP_502_BAD_GATEWAY, failure.code)
        for copy in done_caldav:
            db.delete(copy)
        db.commit()
        if not allowed:
            logger.info("Termin %s gelöscht", event_id)
            return
    done = _at_google(
        db,
        allowed,
        lambda token, calendar, copy: google.delete_event(
            token, calendar.external_id, copy.external_id
        ),
    )
    for copy, _result in done:
        db.delete(copy)
    db.commit()
    logger.info("Termin %s gelöscht", event_id)
