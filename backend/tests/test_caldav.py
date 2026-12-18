"""iCloud/CalDAV: gegen einen echten CalDAV-Server (Radicale), der im Test per WSGI läuft."""

import datetime as dt
from pathlib import Path

import httpx2 as httpx
import icalendar
import pytest
from radicale import Application
from radicale import config as radicale_config
from sqlalchemy import select

from app import caldav, calendar_sync
from app.db import SessionLocal
from app.models import Calendar, CalendarConnection, CalendarEvent
from tests.conftest import SATURDAY_NIGHT_UTC, csrf

USER = "mama@icloud.com"
PASSWORD = "abcd-efgh-ijkl-mnop"
SERVER = "http://dav.test/"

SERIES = """BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//DE
BEGIN:VEVENT
UID:turnen@test
DTSTART;TZID=Europe/Berlin:20261005T160000
DTEND;TZID=Europe/Berlin:20261005T170000
RRULE:FREQ=WEEKLY;COUNT=4
SUMMARY:Turnen
END:VEVENT
END:VCALENDAR
"""

SINGLE = """BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//DE
BEGIN:VEVENT
UID:zahnarzt@test
DTSTART;TZID=Europe/Berlin:20261007T100000
DTEND;TZID=Europe/Berlin:20261007T110000
SUMMARY:Zahnarzt
LOCATION:Praxis
END:VEVENT
END:VCALENDAR
"""


class Server:
    """Radicale mit einem Konto; `dav` spricht direkt mit dem Server (wie die Kalender-App)."""

    def __init__(self, folder: Path):
        self.users = folder / "users"
        self.password = PASSWORD
        self.users.write_text(f"{USER}:{PASSWORD}\n")
        configuration = radicale_config.load()
        configuration.update(
            {
                "storage": {"filesystem_folder": str(folder / "collections")},
                "auth": {
                    "type": "htpasswd",
                    "htpasswd_filename": str(self.users),
                    "htpasswd_encryption": "plain",
                },
                "rights": {"type": "owner_only"},
                "logging": {"level": "warning"},
            },
            "test",
            privileged=True,
        )
        self.transport = httpx.WSGITransport(app=Application(configuration))

    @property
    def dav(self) -> httpx.Client:
        return httpx.Client(transport=self.transport, base_url=SERVER, auth=(USER, self.password))

    def make_calendar(self, slug: str, name: str) -> None:
        body = (
            '<?xml version="1.0"?><C:mkcalendar xmlns:D="DAV:" '
            'xmlns:C="urn:ietf:params:xml:ns:caldav"><D:set><D:prop>'
            f"<D:displayname>{name}</D:displayname></D:prop></D:set></C:mkcalendar>"
        )
        response = self.dav.request("MKCALENDAR", f"/{USER}/{slug}/", content=body.encode())
        assert response.status_code == 201, response.text

    def put(self, slug: str, name: str, ics: str) -> None:
        response = self.dav.put(
            f"/{USER}/{slug}/{name}.ics",
            content=ics.replace("\n", "\r\n").encode(),
            headers={"Content-Type": "text/calendar"},
        )
        assert response.status_code in (201, 204), response.text

    def get(self, slug: str, name: str) -> icalendar.Calendar:
        response = self.dav.get(f"/{USER}/{slug}/{name}")
        assert response.status_code == 200, response.text
        return icalendar.Calendar.from_ical(response.content)

    def files(self, slug: str) -> list[str]:
        response = self.dav.request(
            "PROPFIND", f"/{USER}/{slug}/", headers={"Depth": "1"}, content=b""
        )
        return sorted(
            href.split("/")[-1]
            for href in response.text.split("<href>")[1:]
            for href in [href.split("</href>")[0]]
            if href.endswith(".ics")
        )


@pytest.fixture
def server(tmp_path, monkeypatch):
    from app.config import get_settings

    fake = Server(tmp_path)
    fake.make_calendar("familie", "Familie")
    fake.make_calendar("schule", "Schule")
    monkeypatch.setattr(caldav, "transport", fake.transport)
    monkeypatch.setattr(get_settings(), "token_encryption_key", "ein-langer-test-schluessel")
    import app.api.calendar
    import app.api.calendar_events

    for module in (app.api.calendar, app.api.calendar_events, calendar_sync):
        monkeypatch.setattr(module, "utcnow", lambda: SATURDAY_NIGHT_UTC)
    return fake


def connect(client, me, password=PASSWORD, url=SERVER):
    return client.post(
        "/api/calendar/caldav",
        json={"url": url, "username": USER, "password": password},
        headers=csrf(me),
    )


def calendars(client) -> dict[str, dict]:
    [connection] = client.get("/api/calendar/settings").json()["connections"]
    return {calendar["name"]: calendar for calendar in connection["calendars"]}


def choose(client, me, name, member_id=None, timetable=None):
    body = {"selected": True, "member_id": member_id}
    if timetable is not None:
        body["timetable"] = timetable
    return client.put(
        f"/api/calendar/calendars/{calendars(client)[name]['id']}", json=body, headers=csrf(me)
    )


def stored() -> list[tuple]:
    with SessionLocal() as db:
        return sorted(
            (e.title, e.start_at.astimezone(dt.UTC).isoformat() if e.start_at else None)
            for e in db.scalars(select(CalendarEvent))
        )


def event_id(title: str, start_utc: str | None = None) -> int:
    with SessionLocal() as db:
        for event in db.scalars(select(CalendarEvent).where(CalendarEvent.title == title)):
            if start_utc is None or event.start_at.astimezone(dt.UTC).isoformat() == start_utc:
                return event.id
    raise AssertionError(f"{title} nicht gefunden")


def test_wrong_password(client, parent, server):
    response = connect(client, parent, password="falsch")

    assert response.status_code == 422
    assert response.json() == {"code": "calendar.caldav_auth"}
    with SessionLocal() as db:
        assert db.scalars(select(CalendarConnection)).all() == []


def test_invalid_url(client, parent, server):
    response = connect(client, parent, url="ftp://dav.test/")

    assert response.json() == {"code": "calendar.caldav_invalid_url"}


def test_connect_lists_calendars_and_hides_the_password(client, parent, server):
    response = connect(client, parent)

    assert response.status_code == 200, response.text
    assert PASSWORD not in response.text
    [connection] = response.json()["connections"]
    assert connection["provider"] == "caldav"
    assert connection["account_email"] == USER
    assert connection["can_write"] is True
    names = {c["name"]: c for c in connection["calendars"]}
    assert set(names) == {"Familie", "Schule"}
    assert names["Familie"]["selected"] is False
    assert names["Familie"]["writable"] is True
    with SessionLocal() as db:
        assert PASSWORD not in (db.scalars(select(CalendarConnection)).one().refresh_token or "")


def test_selecting_loads_series_and_single_events(client, parent, server, lena, now):
    server.put("familie", "turnen", SERIES)
    server.put("familie", "zahnarzt", SINGLE)
    connect(client, parent)

    choose(client, parent, "Familie", lena)

    assert stored() == [
        ("Turnen", "2026-10-05T14:00:00+00:00"),
        ("Turnen", "2026-10-12T14:00:00+00:00"),
        ("Turnen", "2026-10-19T14:00:00+00:00"),
        ("Turnen", "2026-10-26T15:00:00+00:00"),
        ("Zahnarzt", "2026-10-07T08:00:00+00:00"),
    ]
    week = client.get("/api/calendar/week", params={"offset": 1}).json()
    [dentist] = [e for day in week["days"] for e in day["events"] if e["title"] == "Zahnarzt"]
    assert dentist["editable"] is True
    assert dentist["member_ids"] == [lena]


def test_create_event(client, parent, server):
    connect(client, parent)
    choose(client, parent, "Familie")
    calendar_id = calendars(client)["Familie"]["id"]

    response = client.post(
        "/api/calendar/events",
        json={
            "calendar_id": calendar_id,
            "title": "Kinderarzt",
            "location": "Praxis Sonne",
            "all_day": False,
            "start_date": "2026-10-06",
            "end_date": "2026-10-06",
            "start_time": "09:30",
            "end_time": "10:00",
        },
        headers=csrf(parent),
    )

    assert response.status_code == 204, response.text
    [name] = server.files("familie")
    [event] = server.get("familie", name).walk("VEVENT")
    assert str(event["SUMMARY"]) == "Kinderarzt"
    assert str(event["LOCATION"]) == "Praxis Sonne"
    assert event["DTSTART"].dt == dt.datetime(2026, 10, 6, 7, 30, tzinfo=dt.UTC)
    assert stored() == [("Kinderarzt", "2026-10-06T07:30:00+00:00")]


def test_create_all_day_event(client, parent, server):
    connect(client, parent)
    choose(client, parent, "Familie")

    client.post(
        "/api/calendar/events",
        json={
            "calendar_id": calendars(client)["Familie"]["id"],
            "title": "Ausflug",
            "all_day": True,
            "start_date": "2026-10-09",
            "end_date": "2026-10-10",
        },
        headers=csrf(parent),
    )

    [name] = server.files("familie")
    [event] = server.get("familie", name).walk("VEVENT")
    assert event["DTSTART"].dt == dt.date(2026, 10, 9)
    # Ende exklusiv wie bei iCalendar üblich.
    assert event["DTEND"].dt == dt.date(2026, 10, 11)


def test_update_single_event(client, parent, server):
    server.put("familie", "zahnarzt", SINGLE)
    connect(client, parent)
    choose(client, parent, "Familie")

    response = client.put(
        f"/api/calendar/events/{event_id('Zahnarzt')}",
        json={
            "title": "Zahnarzt Mia",
            "location": "Praxis",
            "all_day": False,
            "start_date": "2026-10-07",
            "end_date": "2026-10-07",
            "start_time": "11:00",
            "end_time": "11:30",
        },
        headers=csrf(parent),
    )

    assert response.status_code == 204, response.text
    [event] = server.get("familie", "zahnarzt.ics").walk("VEVENT")
    assert str(event["SUMMARY"]) == "Zahnarzt Mia"
    assert event["DTSTART"].dt == dt.datetime(2026, 10, 7, 9, tzinfo=dt.UTC)
    assert stored() == [("Zahnarzt Mia", "2026-10-07T09:00:00+00:00")]


def test_update_one_occurrence_of_a_series(client, parent, server):
    server.put("familie", "turnen", SERIES)
    connect(client, parent)
    choose(client, parent, "Familie")

    response = client.put(
        f"/api/calendar/events/{event_id('Turnen', '2026-10-12T14:00:00+00:00')}",
        json={
            "title": "Turnen (Halle 2)",
            "all_day": False,
            "start_date": "2026-10-12",
            "end_date": "2026-10-12",
            "start_time": "17:00",
            "end_time": "18:00",
        },
        headers=csrf(parent),
    )

    assert response.status_code == 204, response.text
    events = server.get("familie", "turnen.ics").walk("VEVENT")
    assert len(events) == 2
    assert stored() == [
        ("Turnen", "2026-10-05T14:00:00+00:00"),
        ("Turnen", "2026-10-19T14:00:00+00:00"),
        ("Turnen", "2026-10-26T15:00:00+00:00"),
        ("Turnen (Halle 2)", "2026-10-12T15:00:00+00:00"),
    ]
    # Ein zweites Mal ändert dasselbe Vorkommen, statt ein weiteres anzulegen.
    client.put(
        f"/api/calendar/events/{event_id('Turnen (Halle 2)')}",
        json={
            "title": "Turnen (Halle 3)",
            "all_day": False,
            "start_date": "2026-10-12",
            "end_date": "2026-10-12",
            "start_time": "17:00",
            "end_time": "18:00",
        },
        headers=csrf(parent),
    )
    assert len(server.get("familie", "turnen.ics").walk("VEVENT")) == 2
    assert ("Turnen (Halle 3)", "2026-10-12T15:00:00+00:00") in stored()


def test_delete_one_occurrence_of_a_series(client, parent, server):
    server.put("familie", "turnen", SERIES)
    connect(client, parent)
    choose(client, parent, "Familie")

    response = client.delete(
        f"/api/calendar/events/{event_id('Turnen', '2026-10-19T14:00:00+00:00')}",
        headers=csrf(parent),
    )

    assert response.status_code == 204, response.text
    [master] = server.get("familie", "turnen.ics").walk("VEVENT")
    assert "EXDATE" in master
    assert [start for _, start in stored()] == [
        "2026-10-05T14:00:00+00:00",
        "2026-10-12T14:00:00+00:00",
        "2026-10-26T15:00:00+00:00",
    ]
    # Auch nach dem nächsten Abgleich bleibt es weg.
    calendar_sync.sync_all(SATURDAY_NIGHT_UTC + dt.timedelta(hours=7))
    assert len(stored()) == 3


def test_delete_single_event(client, parent, server):
    server.put("familie", "zahnarzt", SINGLE)
    connect(client, parent)
    choose(client, parent, "Familie")

    response = client.delete(f"/api/calendar/events/{event_id('Zahnarzt')}", headers=csrf(parent))

    assert response.status_code == 204
    assert server.files("familie") == []
    assert stored() == []


def test_sync_picks_up_changes(client, parent, server):
    connect(client, parent)
    choose(client, parent, "Familie")
    server.put("familie", "zahnarzt", SINGLE)

    calendar_sync.sync_all(SATURDAY_NIGHT_UTC + dt.timedelta(minutes=5))

    assert stored() == [("Zahnarzt", "2026-10-07T08:00:00+00:00")]


def test_changed_password_asks_to_reconnect(client, parent, server):
    connect(client, parent)
    choose(client, parent, "Familie")
    server.users.write_text(f"{USER}:neues-passwort\n")

    calendar_sync.sync_all(SATURDAY_NIGHT_UTC + dt.timedelta(minutes=5))

    [connection] = client.get("/api/calendar/settings").json()["connections"]
    assert connection["status"] == "reconnect"
    # Neu verbinden mit dem neuen Passwort: dieselbe Verbindung gilt wieder.
    response = connect(client, parent, password="neues-passwort")
    [connection] = response.json()["connections"]
    assert connection["status"] == "ok"
    assert {c["name"]: c["selected"] for c in connection["calendars"]}["Familie"] is True


def test_calendar_gone_at_server_disappears(client, parent, server):
    connect(client, parent)
    server.dav.request("DELETE", f"/{USER}/schule/")

    calendar_sync.sync_all(SATURDAY_NIGHT_UTC + dt.timedelta(minutes=5))

    assert set(calendars(client)) == {"Familie"}


def test_disconnect(client, parent, server):
    server.put("familie", "zahnarzt", SINGLE)
    [connection] = connect(client, parent).json()["connections"]
    choose(client, parent, "Familie")

    response = client.delete(f"/api/calendar/connections/{connection['id']}", headers=csrf(parent))

    assert response.status_code == 204
    assert stored() == []
    # Beim Server bleibt alles, wie es ist.
    assert server.files("familie") == ["zahnarzt.ics"]


def test_needs_encryption_key(client, parent, server, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "token_encryption_key", "")

    assert connect(client, parent).json() == {"code": "calendar.feed_not_configured"}


def test_timetable_needs_a_person(client, parent, server, lena):
    connect(client, parent)

    choose(client, parent, "Schule", lena, timetable=True)
    assert calendars(client)["Schule"]["timetable"] is True
    # Ohne Person kein Stundenplan.
    choose(client, parent, "Schule", None, timetable=True)
    assert calendars(client)["Schule"]["timetable"] is False
    with SessionLocal() as db:
        assert db.scalars(select(Calendar).where(Calendar.timetable)).all() == []


def test_password_follows_redirects_only_within_the_same_domain():
    from app.caldav import _may_follow

    assert _may_follow("https://caldav.icloud.com/", "https://p42-caldav.icloud.com/123/")
    assert _may_follow("http://nas:5232/dav/", "http://nas:5232/dav/user/")
    assert not _may_follow("https://caldav.icloud.com/", "http://p42-caldav.icloud.com/")
    assert not _may_follow("https://caldav.icloud.com/", "https://evil.example.org/")
    assert not _may_follow("http://nas:5232/", "http://other:5232/")
