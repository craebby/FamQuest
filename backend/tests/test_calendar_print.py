"""Kalenderwoche als Bon, für Home Assistant und als Abo (ICS); Druck-Apps im Elternbereich."""

import pytest

from tests.conftest import csrf
from tests.fake_google import all_day, timed
from tests.test_calendar import connect
from tests.test_calendar_sync import FAMILY, MAMA, WINDOW_START, choose, loaded
from tests.test_integrations import bearer, new_token, printer, set_printer  # noqa: F401
from tests.test_tasks import add_member


@pytest.fixture
def calendar(client, parent, fake_google, now, lena):
    """Woche vom 28.09. bis 04.10.2026: Turnen für Lena (Mamas Kalender), ein Ausflug der
    Familie über zwei Tage und ein Termin ohne Titel."""
    fake_google.set_events(
        MAMA,
        [
            timed("t", "2026-10-01T16:00:00+02:00", "2026-10-01T17:30:00+02:00", "Turnen"),
            timed("b", "2026-09-29T08:00:00+02:00", "2026-09-29T09:00:00+02:00", title=None),
        ],
    )
    fake_google.set_events(FAMILY, [all_day("a", "2026-10-03", "2026-10-05", "Ausflug")])
    connect(client, parent, fake_google)
    choose(client, parent, MAMA, lena)
    choose(client, parent, "Familie", None)
    loaded(WINDOW_START)
    return fake_google


@pytest.fixture
def read_key(client, parent) -> str:
    return new_token(client, parent)


@pytest.fixture
def write_key(client, parent) -> str:
    return new_token(client, parent, scope="write", name="Home Assistant")


def day(data: dict, date: str) -> dict:
    return next(d for d in data["days"] if d["date"] == date)


# --- Woche für Home Assistant ----------------------------------------------------------------


def test_week_with_people(client, calendar, read_key, lena):
    response = client.get("/api/v1/calendar/week", headers=bearer(read_key))
    assert response.status_code == 200, response.text
    data = response.json()
    assert (data["start"], data["week"], data["events"]) == ("2026-09-28", 40, 3)
    [turnen] = day(data, "2026-10-01")["events"]
    assert turnen["title"] == "Turnen"
    assert turnen["people"] == ["Lena"]
    assert turnen["member_ids"] == [lena]
    [trip] = day(data, "2026-10-03")["events"]
    assert (trip["title"], trip["all_day"], trip["people"]) == ("Ausflug", True, ["Familie Test"])
    assert day(data, "2026-09-29")["events"][0]["title"] == "Beschäftigt"
    english = client.get("/api/v1/calendar/week?lang=en", headers=bearer(read_key)).json()
    assert day(english, "2026-09-29")["events"][0]["title"] == "Busy"


def test_week_of_one_person_keeps_family_events(client, parent, calendar, read_key):
    papa = add_member(client, parent, "Papa", "blue")
    data = client.get(f"/api/v1/calendar/week?member={papa}", headers=bearer(read_key)).json()
    assert [e["title"] for d in data["days"] for e in d["events"]] == ["Ausflug", "Ausflug"]


def test_week_needs_a_token(client, calendar):
    assert client.get("/api/v1/calendar/week").status_code == 401


def test_receipt_text(client, calendar, read_key):
    response = client.get("/api/v1/calendar/receipt?width=32", headers=bearer(read_key))
    text = response.text
    assert all(len(line) <= 32 for line in text.splitlines())
    assert "Woche 40: 28.09. - 04.10.2026" in text
    assert "DONNERSTAG 01.10." in text
    assert "16:00 Turnen (Lena)" in text
    assert "*     Ausflug (Familie Test)" in text
    assert "3 Termine" in text
    assert "* = Ganztägig" in text
    # Tage ohne Termine stehen trotzdem da.
    assert "MONTAG 28.09.\n      frei" in text


def test_receipt_markup(client, calendar, read_key):
    response = client.get(
        "/api/v1/calendar/receipt?format=markup&lang=en", headers=bearer(read_key)
    )
    lines = response.text.splitlines()
    assert lines[:2] == ["# Week 40", "> Sep 28 - Oct 4, 2026"]
    assert "## Thursday, Oct 1" in lines
    assert "- 16:00 Turnen (Lena)" in lines
    assert "- All day: Ausflug (Familie Test)" in lines
    assert lines[-1] == "---"


# --- Drucken --------------------------------------------------------------------------------


def test_print_week_from_the_display(client, parent, calendar, printer):  # noqa: F811
    set_printer(client, parent, "http://drucker.example/print", 32)
    response = client.post(
        "/api/calendar/print", json={"offset": 0, "lang": "de"}, headers=csrf(parent)
    )
    assert response.json() == {"events": 3}
    [sent] = printer
    assert sent["kind"] == "calendar_week"
    assert (sent["week"], sent["start"], sent["events"]) == (40, "2026-09-28", 3)
    assert sent["markup"].startswith("# Woche 40\n")
    assert "16:00 Turnen (Lena)" in sent["text"]
    assert len(sent["days"]) == 7


def test_print_week_needs_a_printer(client, parent, calendar):
    response = client.post("/api/calendar/print", json={}, headers=csrf(parent))
    assert response.json() == {"code": "print.not_configured"}


def test_print_next_week_from_home_assistant(client, parent, calendar, printer, write_key):  # noqa: F811
    set_printer(client, parent, "http://drucker.example/print")
    response = client.post("/api/v1/calendar/print?offset=1", headers=bearer(write_key))
    assert response.json() == {"events": 0}  # der Ausflug endet am Sonntag davor
    assert printer[0]["start"] == "2026-10-05"


def test_print_needs_write_access(client, calendar, read_key):
    response = client.post("/api/v1/calendar/print", headers=bearer(read_key))
    assert response.json() == {"code": "api.read_only"}


# --- Abo (ICS) ------------------------------------------------------------------------------


def test_ics_feed_with_key_in_the_address(client, calendar, read_key):
    response = client.get(f"/api/v1/calendar.ics?key={read_key}")
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/calendar")
    body = response.text
    assert body.startswith("BEGIN:VCALENDAR\r\n")
    assert body.endswith("END:VCALENDAR\r\n")
    assert "X-WR-CALNAME:Familie Test\r\n" in body
    assert "SUMMARY:Turnen (Lena)\r\n" in body
    assert "DTSTART:20261001T140000Z\r\n" in body
    assert "DTSTART;VALUE=DATE:20261003\r\nDTEND;VALUE=DATE:20261005\r\n" in body
    assert "CATEGORIES:Familie Test\r\n" in body
    assert body.count("BEGIN:VEVENT") == 3


def test_ics_feed_of_one_person(client, parent, calendar, read_key, lena):
    papa = add_member(client, parent, "Papa", "blue")
    body = client.get(f"/api/v1/calendar.ics?key={read_key}&member={papa}").text
    assert "X-WR-CALNAME:Familie Test: Papa" in body
    assert body.count("BEGIN:VEVENT") == 1
    lena_feed = client.get(f"/api/v1/calendar.ics?member={lena}", headers=bearer(read_key)).text
    assert lena_feed.count("BEGIN:VEVENT") == 3


def test_ics_feed_needs_a_valid_key(client, calendar):
    assert client.get("/api/v1/calendar.ics").status_code == 401
    assert client.get("/api/v1/calendar.ics?key=fq_falsch").status_code == 401


def test_only_the_feed_takes_the_key_in_the_address(client, calendar, read_key):
    assert client.get(f"/api/v1/calendar/week?key={read_key}").status_code == 401


def test_ics_escapes_and_folds_long_lines():
    from app.calendar_feed import _escape, _fold

    assert _escape("a,b;c\\d\ne") == "a\\,b\\;c\\\\d\\ne"
    folded = _fold("SUMMARY:" + "ä" * 100)
    assert all(len(line.encode()) <= 75 for line in folded)
    assert all(line.startswith(" ") for line in folded[1:])


# --- Druck-Apps ------------------------------------------------------------------------------


def apps_body(apps: list[dict]) -> dict:
    return {"url": None, "width": 32, "apps": apps}


def test_print_apps(client, parent):
    labels = {"name": "Etiketten", "url": "http://drucker.fritz.box:8200/", "icon": "label"}
    horses = {"name": "Pferdekarten", "url": "http://drucker.fritz.box:8200/pferd"}
    response = client.put(
        "/api/integrations/printer", json=apps_body([labels, horses]), headers=csrf(parent)
    )
    assert response.status_code == 200, response.text
    assert response.json()["apps"] == [labels, {**horses, "icon": "printer"}]
    assert client.get("/api/integrations/printer").json()["apps"][1]["name"] == "Pferdekarten"


@pytest.mark.parametrize(
    "app",
    [
        {"name": "X", "url": "javascript:alert(1)"},
        {"name": "", "url": "http://drucker.fritz.box:8200/"},
        {"name": "X", "url": "http://drucker.fritz.box:8200/", "icon": "bomb"},
    ],
)
def test_print_apps_are_checked(client, parent, app):
    response = client.put("/api/integrations/printer", json=apps_body([app]), headers=csrf(parent))
    assert response.status_code == 422


def test_at_most_six_print_apps(client, parent):
    app = {"name": "X", "url": "http://drucker.fritz.box:8200/"}
    response = client.put(
        "/api/integrations/printer", json=apps_body([app] * 7), headers=csrf(parent)
    )
    assert response.status_code == 422
