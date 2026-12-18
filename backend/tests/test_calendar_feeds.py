"""Kalender per Link abonnieren (ICS): iCloud-Freigabe, Untis-Stundenplan und Co."""

import datetime as dt

import httpx2 as httpx
import pytest
from sqlalchemy import select

from app import calendar_sync, ics_feed
from app.db import SessionLocal
from app.models import CalendarConnection, CalendarEvent
from tests.conftest import SATURDAY_NIGHT_UTC, csrf
from tests.test_tasks import add_member

URL = "https://p42-caldav.icloud.com/published/2/GEHEIM"
BERLIN = dt.timezone(dt.timedelta(hours=2))

SCHOOL = """BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Untis//DE
X-WR-CALNAME:Stundenplan Lena
BEGIN:VEVENT
UID:mathe@untis
DTSTART;TZID=Europe/Berlin:20261005T080000
DTEND;TZID=Europe/Berlin:20261005T084500
RRULE:FREQ=WEEKLY;COUNT=3
EXDATE;TZID=Europe/Berlin:20261012T080000
SUMMARY:Mathe
LOCATION:Raum 12
END:VEVENT
BEGIN:VEVENT
UID:ausflug@untis
DTSTART;VALUE=DATE:20261007
SUMMARY:Wandertag
END:VEVENT
BEGIN:VEVENT
UID:abgesagt@untis
DTSTART;TZID=Europe/Berlin:20261006T100000
DTEND;TZID=Europe/Berlin:20261006T110000
STATUS:CANCELLED
SUMMARY:Fällt aus
END:VEVENT
BEGIN:VEVENT
UID:schwimmen@untis
DTSTART:20261008T140000
DURATION:PT1H30M
SUMMARY:Schwimmen
END:VEVENT
END:VCALENDAR
""".encode()


class FakeServer:
    """Liefert eine ICS-Datei; merkt sich die Abrufe."""

    def __init__(self):
        self.body = SCHOOL
        self.status = 200
        self.requests: list[str] = []
        self.error: Exception | None = None

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(str(request.url))
        if self.error is not None:
            raise self.error
        return httpx.Response(self.status, content=self.body)


@pytest.fixture
def server(monkeypatch):
    from app.config import get_settings

    fake = FakeServer()
    monkeypatch.setattr(ics_feed, "transport", httpx.MockTransport(fake.handler))
    monkeypatch.setattr(get_settings(), "token_encryption_key", "ein-langer-test-schluessel")
    import app.api.calendar

    monkeypatch.setattr(app.api.calendar, "utcnow", lambda: SATURDAY_NIGHT_UTC)
    monkeypatch.setattr(calendar_sync, "utcnow", lambda: SATURDAY_NIGHT_UTC)
    return fake


def add_feed(client, me, url=URL, **body):
    return client.post("/api/calendar/feeds", json={"url": url, **body}, headers=csrf(me))


def titles() -> list[str | None]:
    with SessionLocal() as db:
        return sorted(e.title for e in db.scalars(select(CalendarEvent)))


def test_subscribe_loads_events(client, parent, server, lena):
    response = add_feed(
        client, parent, url="webcal://p42-caldav.icloud.com/published/2/GEHEIM", member_id=lena
    )

    assert response.status_code == 200, response.text
    # webcal:// wird als https abgerufen.
    assert server.requests == [URL]
    [connection] = response.json()["connections"]
    assert connection["provider"] == "ics"
    # Der geheime Teil des Links wird nie angezeigt.
    assert connection["account_email"] == "p42-caldav.icloud.com"
    assert "GEHEIM" not in response.text
    [calendar] = connection["calendars"]
    assert calendar["name"] == "Stundenplan Lena"
    assert calendar["selected"] is True
    assert calendar["member_id"] == lena
    assert calendar["sync_error"] is None
    # Mathe zweimal (eine Woche ausgelassen), abgesagte Stunde fehlt.
    assert titles() == ["Mathe", "Mathe", "Schwimmen", "Wandertag"]


def test_link_is_stored_encrypted(client, parent, server):
    add_feed(client, parent)

    with SessionLocal() as db:
        connection = db.scalars(select(CalendarConnection)).one()
    assert "GEHEIM" not in (connection.feed_url or "")
    assert connection.refresh_token is None


def test_events_show_in_week(client, parent, server, lena, now):
    add_feed(client, parent, member_id=lena, name="Schule")

    response = client.get("/api/calendar/week", params={"offset": 1})

    days = {day["date"]: day["events"] for day in response.json()["days"]}
    [math] = days["2026-10-05"]
    assert math["title"] == "Mathe"
    assert math["member_ids"] == [lena]
    assert math["recurring"] is True
    assert math["editable"] is False
    assert math["calendars"] == ["Schule"]
    assert math["location"] == "Raum 12"
    [swim] = days["2026-10-08"]
    # Ohne Zeitzone gilt die Uhrzeit der Familie.
    assert swim["start"] == "2026-10-08T12:00:00Z"
    assert swim["end"] == "2026-10-08T13:30:00Z"
    assert days["2026-10-07"][0]["all_day"] is True


@pytest.mark.parametrize(
    ("url", "code"),
    [
        ("ftp://example.org/x.ics", "calendar.feed_invalid_url"),
        ("kein link", "calendar.feed_invalid_url"),
    ],
)
def test_invalid_url(client, parent, server, url, code):
    response = add_feed(client, parent, url=url)

    assert response.status_code == 422
    assert response.json() == {"code": code}
    assert server.requests == []


@pytest.mark.parametrize(
    ("status", "body", "error", "code"),
    [
        (404, b"", None, "calendar.feed_not_found"),
        (500, b"", None, "calendar.feed_unreachable"),
        (200, b"<html>Anmelden</html>", None, "calendar.feed_invalid"),
        (200, b"", httpx.ConnectError("weg"), "calendar.feed_unreachable"),
    ],
)
def test_broken_feed_is_not_saved(client, parent, server, status, body, error, code):
    server.status, server.body, server.error = status, body, error

    response = add_feed(client, parent)

    assert response.status_code == 422
    assert response.json() == {"code": code}
    with SessionLocal() as db:
        assert db.scalars(select(CalendarConnection)).all() == []


def test_same_link_only_once(client, parent, server):
    add_feed(client, parent)

    response = add_feed(client, parent, url="webcal://p42-caldav.icloud.com/published/2/GEHEIM")

    assert response.status_code == 409
    assert response.json() == {"code": "calendar.feed_exists"}


def test_needs_encryption_key(client, parent, server, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "token_encryption_key", "")

    response = add_feed(client, parent)

    assert response.status_code == 409
    assert response.json() == {"code": "calendar.feed_not_configured"}
    assert client.get("/api/calendar/settings").json()["feeds_configured"] is False


def test_needs_unlocked_parent_area(client, admin, server):
    response = add_feed(client, admin)

    assert response.status_code == 403


def test_unknown_member(client, parent, server):
    response = add_feed(client, parent, member_id=999)

    assert response.status_code == 404


def test_background_sync_reloads_after_a_while(client, parent, server):
    add_feed(client, parent)
    server.body = SCHOOL.replace(b"Wandertag", b"Sportfest")

    # Gerade erst geladen: kein neuer Abruf.
    assert calendar_sync.sync_all(SATURDAY_NIGHT_UTC + dt.timedelta(minutes=5))
    assert len(server.requests) == 1
    assert calendar_sync.sync_all(SATURDAY_NIGHT_UTC + dt.timedelta(minutes=20))

    assert len(server.requests) == 2
    assert "Sportfest" in titles()


def test_background_error_keeps_events(client, parent, server):
    add_feed(client, parent)
    server.status = 503

    assert calendar_sync.sync_all(SATURDAY_NIGHT_UTC + dt.timedelta(minutes=20))

    [connection] = client.get("/api/calendar/settings").json()["connections"]
    assert connection["calendars"][0]["sync_error"] == "calendar.feed_unreachable"
    assert len(titles()) == 4
    # Nach einem Fehler wird es beim nächsten Durchlauf gleich wieder versucht.
    server.status = 200
    assert calendar_sync.sync_all(SATURDAY_NIGHT_UTC + dt.timedelta(minutes=25))
    [connection] = client.get("/api/calendar/settings").json()["connections"]
    assert connection["calendars"][0]["sync_error"] is None


def test_sync_now_works_without_google(client, parent, server):
    add_feed(client, parent)

    response = client.post("/api/calendar/sync", headers=csrf(parent))

    assert response.status_code == 200


def test_remove_feed(client, parent, server):
    [connection] = add_feed(client, parent).json()["connections"]

    response = client.delete(f"/api/calendar/connections/{connection['id']}", headers=csrf(parent))

    assert response.status_code == 204
    assert titles() == []


def test_deselect_and_reselect(client, parent, server):
    [connection] = add_feed(client, parent).json()["connections"]
    calendar_id = connection["calendars"][0]["id"]

    client.put(
        f"/api/calendar/calendars/{calendar_id}",
        json={"selected": False, "member_id": None},
        headers=csrf(parent),
    )
    assert titles() == []
    # Wieder einschalten lädt im Hintergrund neu.
    client.put(
        f"/api/calendar/calendars/{calendar_id}",
        json={"selected": True, "member_id": None},
        headers=csrf(parent),
    )
    assert len(titles()) == 4


def test_parse_keeps_override_of_single_occurrence():
    data = SCHOOL.replace(
        b"END:VCALENDAR",
        b"BEGIN:VEVENT\nUID:mathe@untis\nRECURRENCE-ID;TZID=Europe/Berlin:20261019T080000\n"
        b"DTSTART;TZID=Europe/Berlin:20261019T100000\nDTEND;TZID=Europe/Berlin:20261019T104500\n"
        b"SUMMARY:Mathe (verlegt)\nEND:VEVENT\nEND:VCALENDAR",
    )
    from zoneinfo import ZoneInfo

    feed = ics_feed.parse(
        data, (dt.date(2026, 9, 28), dt.date(2026, 11, 1)), ZoneInfo("Europe/Berlin")
    )

    math = sorted(
        (e["start_at"], e["title"]) for e in feed.events if e["ical_uid"] == "mathe@untis"
    )
    assert [title for _, title in math] == ["Mathe", "Mathe (verlegt)"]
    assert math[1][0] == dt.datetime(2026, 10, 19, 10, tzinfo=BERLIN)


def test_member_deleted_unselects_feed(client, parent, server):
    member = add_member(client, parent, name="Tom")
    add_feed(client, parent, member_id=member)

    client.delete(f"/api/members/{member}", headers=csrf(parent))

    assert titles() == []


# --- Stundenplan je Kind ------------------------------------------------------------------


def as_timetable(client, me, calendar_id, member_id):
    return client.put(
        f"/api/calendar/calendars/{calendar_id}",
        json={"selected": True, "member_id": member_id, "timetable": True},
        headers=csrf(me),
    )


def test_timetable_shows_lessons_only_on_its_own_page(client, parent, server, lena, now):
    [connection] = add_feed(client, parent, member_id=lena, name="Schule").json()["connections"]
    calendar_id = connection["calendars"][0]["id"]

    response = as_timetable(client, parent, calendar_id, lena)

    assert response.status_code == 200, response.text
    status = client.get("/api/calendar/status").json()
    assert status == {"enabled": False, "timetable_member_ids": [lena]}
    # Nicht im Familienkalender …
    week = client.get("/api/calendar/week", params={"offset": 1}).json()
    assert all(day["events"] == [] for day in week["days"])
    upcoming = client.get("/api/calendar/upcoming", params={"limit": 20}).json()
    assert upcoming["events"] == []
    # … sondern auf der Seite „Stundenplan“.
    plan = client.get(f"/api/timetable/{lena}", params={"offset": 1}).json()
    assert plan["start"] == "2026-10-05"
    days = {day["date"]: day["lessons"] for day in plan["days"]}
    [math] = days["2026-10-05"]
    assert math["title"] == "Mathe"
    assert math["location"] == "Raum 12"
    assert math["start"] == "2026-10-05T06:00:00Z"
    assert days["2026-10-07"][0]["all_day"] is True
    assert [lesson["title"] for lesson in days["2026-10-08"]] == ["Schwimmen"]
    assert days["2026-10-06"] == []


def test_subscribe_directly_as_timetable(client, parent, server, lena):
    response = add_feed(client, parent, member_id=lena, timetable=True)

    assert response.status_code == 200, response.text
    [calendar] = response.json()["connections"][0]["calendars"]
    assert calendar["timetable"] is True
    assert calendar["writable"] is False
    status = client.get("/api/calendar/status").json()
    assert status == {"enabled": False, "timetable_member_ids": [lena]}


def test_timetable_subscription_needs_a_person(client, parent, server):
    response = add_feed(client, parent, timetable=True)

    assert response.status_code == 422
    assert response.json()["code"] == "calendar.timetable_needs_member"


def test_timetable_of_another_child_is_empty(client, parent, server, lena):
    tom = add_member(client, parent, name="Tom", color="blue")
    [connection] = add_feed(client, parent, member_id=lena).json()["connections"]
    as_timetable(client, parent, connection["calendars"][0]["id"], lena)

    plan = client.get(f"/api/timetable/{tom}", params={"offset": 1}).json()

    assert all(day["lessons"] == [] for day in plan["days"])


def test_timetable_lessons_get_symbols(client, parent, server, lena, now):
    client.put(
        "/api/calendar/symbols",
        json={"symbols": [{"icon": "fluent-emoji-flat:person-swimming", "terms": ["Schwimmen"]}]},
        headers=csrf(parent),
    )
    [connection] = add_feed(client, parent, member_id=lena).json()["connections"]
    as_timetable(client, parent, connection["calendars"][0]["id"], lena)

    plan = client.get(f"/api/timetable/{lena}", params={"offset": 1}).json()

    [swim] = next(day["lessons"] for day in plan["days"] if day["date"] == "2026-10-08")
    assert swim["icon"] == "fluent-emoji-flat:person-swimming"


def test_timetable_for_unknown_member(client, admin, server):
    assert client.get("/api/timetable/999").status_code == 404


def test_timetable_needs_login(client, server):
    assert client.get("/api/timetable/1").status_code == 401
