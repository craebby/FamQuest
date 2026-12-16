import datetime as dt

import pytest

from tests.conftest import csrf
from tests.test_weather import KOELN, open_meteo, set_place  # noqa: F401

# --- Eigene Apps ------------------------------------------------------------------------------

LABELS = {"name": "Etiketten", "url": "http://drucker.fritz.box:8200/", "icon": "label"}
SERVER = {"name": "Server", "url": "https://homelab.fritz.box/"}


def put_apps(client, me, apps):
    return client.put("/api/apps", json={"apps": apps}, headers=csrf(me))


def test_apps(client, parent):
    assert client.get("/api/apps").json() == []
    response = put_apps(client, parent, [LABELS, SERVER])
    assert response.status_code == 200, response.text
    assert response.json() == [LABELS, {**SERVER, "icon": "globe-with-meridians"}]
    assert client.get("/api/apps").json()[1]["name"] == "Server"


def test_apps_need_the_pin(client, admin):
    assert put_apps(client, admin, [LABELS]).status_code == 403


@pytest.mark.parametrize(
    "app",
    [
        {"name": "X", "url": "javascript:alert(1)"},
        {"name": "", "url": "http://drucker.fritz.box:8200/"},
        {"name": "X", "url": "http://drucker.fritz.box:8200/", "icon": "bomb"},
    ],
)
def test_apps_are_checked(client, parent, app):
    assert put_apps(client, parent, [app]).status_code == 422


def test_at_most_eight_apps(client, parent):
    assert put_apps(client, parent, [LABELS] * 8).status_code == 200
    assert put_apps(client, parent, [LABELS] * 9).status_code == 422


def test_printer_leaves_the_apps_alone(client, parent):
    put_apps(client, parent, [LABELS])
    response = client.put(
        "/api/integrations/printer", json={"url": None, "width": 32}, headers=csrf(parent)
    )
    assert response.status_code == 200, response.text
    assert "apps" not in response.json()
    assert client.get("/api/apps").json() == [LABELS]


def test_old_print_apps_become_apps(client, admin):
    """Die Migration benennt nur die Spalte um; gespeicherte Druck-Apps bleiben erhalten."""
    from app.db import SessionLocal
    from app.models import Family

    with SessionLocal() as db:
        db.query(Family).one().apps = [{"name": "Druckstation", "url": LABELS["url"]}]
        db.commit()
    assert client.get("/api/apps").json()[0]["icon"] == "globe-with-meridians"


# --- Abendmodus -------------------------------------------------------------------------------

# Am 3. Oktober 2026 geht die Sonne in Köln laut FakeOpenMeteo um 19:05 unter.


def at(now, hour, minute=0):
    """Uhr auf den 3. Oktober in Berlin stellen (UTC+2)."""
    now["value"] = dt.datetime(2026, 10, 3, hour - 2, minute, tzinfo=dt.UTC)


def evening(client) -> dict:
    response = client.get("/api/evening")
    assert response.status_code == 200, response.text
    return response.json()


def test_evening_is_off_by_default(client, admin, now):
    at(now, 12)
    assert evening(client)["enabled"] is False


def test_switching_needs_the_pin(client, admin):
    response = client.put("/api/evening", json={"enabled": True}, headers=csrf(admin))
    assert response.status_code == 403


def test_evening_starts_at_sunset(client, parent, now, open_meteo):  # noqa: F811
    set_place(client, parent)
    response = client.put("/api/evening", json={"enabled": True}, headers=csrf(parent))
    assert response.status_code == 200, response.text
    assert response.json()["enabled"] is True

    at(now, 18, 30)
    state = evening(client)
    assert state["active"] is False
    assert dt.datetime.fromisoformat(state["until"]) == dt.datetime(
        2026, 10, 3, 17, 5, tzinfo=dt.UTC
    )

    at(now, 19, 10)
    state = evening(client)
    assert state["active"] is True
    # Bis zum Ende des Nachtfensters am Morgen (Standard 06:00 Berlin = 04:00 UTC).
    assert dt.datetime.fromisoformat(state["until"]) == dt.datetime(
        2026, 10, 4, 4, 0, tzinfo=dt.UTC
    )


def test_evening_lasts_until_the_night_window_ends(client, parent, now, open_meteo):  # noqa: F811
    set_place(client, parent)
    frame = client.get("/api/frame/settings").json()
    client.put(
        "/api/frame/settings",
        json={**frame, "night_enabled": True, "night_end": "07:30"},
        headers=csrf(parent),
    )
    at(now, 7, 0)
    state = evening(client)
    assert state["active"] is True
    assert dt.datetime.fromisoformat(state["until"]) == dt.datetime(
        2026, 10, 3, 5, 30, tzinfo=dt.UTC
    )
    at(now, 8, 0)
    assert evening(client)["active"] is False


def test_without_place_evening_starts_at_seven(client, admin, now, open_meteo):  # noqa: F811
    at(now, 18, 59)
    assert evening(client)["active"] is False
    at(now, 19, 0)
    assert evening(client)["active"] is True
    assert open_meteo.requests == []


def test_without_weather_evening_starts_at_seven(client, parent, now, open_meteo):  # noqa: F811
    set_place(client, parent)
    open_meteo.fail = True
    at(now, 19, 1)
    assert evening(client)["active"] is True


def test_without_night_mode_evening_ends_at_six(client, parent, now, open_meteo):  # noqa: F811
    frame = client.get("/api/frame/settings").json()
    client.put(
        "/api/frame/settings",
        json={**frame, "night_enabled": False, "night_end": "07:30"},
        headers=csrf(parent),
    )
    at(now, 6, 30)
    assert evening(client)["active"] is False
