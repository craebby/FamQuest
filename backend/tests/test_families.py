"""Mehrere Familien auf einer Installation (Phase 17, MULTI_FAMILY)."""

import shutil
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app import central, db, families, tenancy
from app.auth import SESSION_COOKIE
from app.cli import main as cli
from app.config import get_settings
from tests.conftest import SETUP_DATA, UPLOAD_DIR, csrf, run_setup
from tests.test_members import LENA, image_bytes, upload

BERGER = {**SETUP_DATA, "family_name": "Familie Berger", "email": "anna@berger.example"}


def _drop_family_databases() -> None:
    settings = get_settings()
    admin = create_engine(settings.database_url("postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        names = conn.scalars(
            text("SELECT datname FROM pg_database WHERE datname = :central OR datname LIKE :f"),
            {"central": settings.central_db, "f": f"{settings.postgres_db}\\_f%"},
        ).all()
        for name in names:
            conn.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))
    admin.dispose()


def _reset_connections() -> None:
    central.forget()
    central.central_engine().dispose()
    central.central_engine.cache_clear()
    for engine in db._engines.values():
        engine.dispose()
    db._engines.clear()


@pytest.fixture
def multi(monkeypatch) -> Iterator:
    """App mit MULTI_FAMILY; zentrale Datenbank frisch angelegt, erste Familie eingetragen."""
    from app.main import create_app

    monkeypatch.setattr(get_settings(), "multi_family", True)
    _reset_connections()
    _drop_family_databases()
    families.migrate_all()
    yield create_app(get_settings())
    _reset_connections()
    _drop_family_databases()
    shutil.rmtree(UPLOAD_DIR / "f2", ignore_errors=True)


@pytest.fixture
def first(multi) -> Iterator[tuple[TestClient, dict]]:
    """Erste Familie eingerichtet und angemeldet."""
    with TestClient(multi) as client:
        yield client, run_setup(client)


def unlock(client, me) -> None:
    response = client.post("/api/parent/unlock", json={"pin": "1234"}, headers=csrf(me))
    assert response.status_code == 200, response.text


def new_family(name: str = "Familie Berger") -> str:
    _, invite = families.create_family(name)
    return invite


@pytest.fixture
def second(multi, first) -> Iterator[tuple[TestClient, dict]]:
    """Zweite Familie per Einladungslink eingerichtet und angemeldet."""
    invite = new_family()
    with TestClient(multi) as client:
        yield client, run_setup(client, **BERGER, invite=invite)


def test_first_family_keeps_its_cookie(first):
    client, me = first
    assert me["family"]["name"] == "Familie Test"
    # Die erste Familie bekommt keine Kennung im Cookie: bisherige Sessions gelten weiter.
    assert not client.cookies[SESSION_COOKIE].startswith("f")
    assert central.family_for_email(SETUP_DATA["email"]) == tenancy.FIRST
    assert central.family(tenancy.FIRST).name == "Familie Test"


def test_existing_installation_becomes_first_family(client, admin, monkeypatch):
    """Wird MULTI_FAMILY später eingeschaltet, kommen die vorhandenen Konten in die Liste."""
    monkeypatch.setattr(get_settings(), "multi_family", True)
    _reset_connections()
    _drop_family_databases()
    try:
        families.migrate_all()
        assert [f.name for f in central.families()] == ["Familie Test"]
        assert central.family_for_email("mama@example.org") == tenancy.FIRST
        # Ein zweiter Start ändert nichts.
        families.migrate_all()
        assert len(central.families()) == 1
    finally:
        _reset_connections()
        _drop_family_databases()


def test_invite_sets_up_a_separate_family(multi, second, first):
    client, me = second
    assert me["family"]["name"] == "Familie Berger"
    assert client.cookies[SESSION_COOKIE].startswith("f2.")
    assert central.family(2).db_name == f"{get_settings().postgres_db}_f2"

    unlock(client, me)
    created = client.post("/api/members", json={**LENA, "name": "Paul"}, headers=csrf(me))
    assert created.status_code == 201, created.text
    first_client, first_me = first
    unlock(first_client, first_me)
    first_client.post("/api/members", json=LENA, headers=csrf(first_me))

    assert [m["name"] for m in client.get("/api/members").json()] == ["Paul"]
    assert [m["name"] for m in first_client.get("/api/members").json()] == ["Lena"]
    assert first_client.get("/api/auth/me").json()["family"]["name"] == "Familie Test"


def test_invite_works_only_once(multi, first):
    invite = new_family()
    with TestClient(multi) as client:
        status = client.get("/api/setup/status", params={"invite": invite}).json()
        assert status["setup_required"] is True
        run_setup(client, **BERGER, invite=invite)
    with TestClient(multi) as client:
        assert client.get("/api/setup/status", params={"invite": invite}).status_code == 404
        response = client.post("/api/setup", json={**BERGER, "invite": invite})
        assert response.json()["code"] == "setup.invite_invalid"


def test_invalid_invite_and_setup_without_invite(multi, first):
    with TestClient(multi) as client:
        response = client.get("/api/setup/status", params={"invite": "falsch"})
        assert response.json()["code"] == "setup.invite_invalid"
        # Ohne Einladung ist die erste Familie gemeint, und die ist schon eingerichtet.
        assert client.get("/api/setup/status").json()["setup_required"] is False
        response = client.post("/api/setup", json=BERGER)
        assert response.json()["code"] == "setup.already_done"


def test_email_belongs_to_one_family(multi, first):
    invite = new_family()
    with TestClient(multi) as client:
        response = client.post("/api/setup", json={**SETUP_DATA, "invite": invite})
        assert response.status_code == 409
        assert response.json()["code"] == "setup.email_taken"
        # Der Link bleibt gültig.
        run_setup(client, **BERGER, invite=invite)


def test_login_picks_the_family(multi, second):
    with TestClient(multi) as client:
        response = client.post(
            "/api/auth/login", json={"email": "Anna@Berger.example", "password": "sehr-geheim-123"}
        )
        assert response.status_code == 200, response.text
        assert response.json()["family"]["name"] == "Familie Berger"
        assert client.cookies[SESSION_COOKIE].startswith("f2.")

        wrong = client.post(
            "/api/auth/login", json={"email": "niemand@example.org", "password": "x" * 12}
        )
        assert wrong.json()["code"] == "auth.invalid_credentials"


def test_cookie_cannot_switch_family(multi, second, first):
    """Ein Cookie der zweiten Familie mit anderer Kennung passt in keiner Datenbank."""
    client, _ = second
    token = tenancy.split_cookie(client.cookies[SESSION_COOKIE])[1]
    with TestClient(multi) as other:
        other.cookies.set(SESSION_COOKIE, token)
        assert other.get("/api/auth/me").status_code == 401
        other.cookies.set(SESSION_COOKIE, f"f9.{token}")
        assert other.get("/api/auth/me").status_code == 401


def test_api_key_carries_the_family(multi, second, first):
    client, me = second
    unlock(client, me)
    client.post("/api/members", json={**LENA, "name": "Paul"}, headers=csrf(me))
    response = client.post(
        "/api/integrations/tokens", json={"name": "HA", "scope": "read"}, headers=csrf(me)
    )
    token = response.json()["token"]
    assert token.startswith("fq2_")

    with TestClient(multi) as ha:
        summary = ha.get("/api/v1/todos", headers={"Authorization": f"Bearer {token}"})
        assert summary.status_code == 200, summary.text
        # Ohne Kennung landet der Schlüssel bei der ersten Familie und ist dort unbekannt.
        plain = "fq_" + token.removeprefix("fq2_")
        response = ha.get("/api/v1/todos", headers={"Authorization": f"Bearer {plain}"})
        assert response.status_code == 401


def test_uploads_are_kept_apart(multi, second):
    client, me = second
    unlock(client, me)
    member = client.post("/api/members", json=LENA, headers=csrf(me)).json()
    response = upload(client, me, member["id"], image_bytes())
    assert response.status_code == 200, response.text
    stored = list((UPLOAD_DIR / "f2" / "avatars").iterdir())
    assert len(stored) == 1
    assert not (UPLOAD_DIR / "avatars").exists() or not list((UPLOAD_DIR / "avatars").iterdir())
    assert client.get(response.json()["avatar_url"]).status_code == 200


def test_suspended_family_is_locked_out(multi, second, first):
    client, _ = second
    families.set_suspended(2, True)
    response = client.get("/api/auth/me")
    assert response.status_code == 403
    assert response.json()["code"] == "auth.family_suspended"
    with TestClient(multi) as other:
        response = other.post(
            "/api/auth/login", json={"email": BERGER["email"], "password": BERGER["password"]}
        )
        assert response.json()["code"] == "auth.family_suspended"
    # Die erste Familie merkt davon nichts und lässt sich selbst nicht sperren.
    assert first[0].get("/api/auth/me").status_code == 200
    with pytest.raises(ValueError):
        families.set_suspended(tenancy.FIRST, True)

    families.set_suspended(2, False)
    assert client.get("/api/auth/me").status_code == 200


def test_background_jobs_run_for_each_active_family(multi, second):
    families.create_family("Familie Gesperrt")
    families.set_suspended(3, True)
    seen = []
    families.for_each_family(lambda: seen.append(tenancy.current()))
    assert seen == [1, 2]


def test_background_job_failure_does_not_stop_others(multi, second):
    seen = []

    def job():
        if tenancy.current() == 1:
            raise RuntimeError("kaputt")
        seen.append(tenancy.current())

    families.for_each_family(job)
    assert seen == [2]


def test_cli_adds_and_lists_families(multi, first, capsys):
    assert cli(["add-family", "Familie Kurz"]) == 0
    out = capsys.readouterr().out
    assert "Familie 2 angelegt" in out and "/setup?invite=" in out
    assert cli(["suspend", "2"]) == 0
    cli(["families"])
    out = capsys.readouterr().out
    assert "Familie Test" in out and "Familie Kurz" in out and "gesperrt" in out


def test_single_family_ignores_invites(client, admin):
    """Ohne MULTI_FAMILY gibt es keine Einladungen; alles bleibt wie bisher."""
    assert client.get("/api/setup/status", params={"invite": "x"}).status_code == 404
    assert client.get("/api/setup/status").json()["setup_required"] is False
    assert cli(["add-family", "Nein"]) == 1


# --- Verwaltung im Elternbereich (Etappe 2) ----------------------------------------------


def test_only_the_operator_manages_families(multi, second, first):
    first_client, first_me = first
    assert first_me["operator"] is True
    # Erst nach der Eltern-PIN.
    assert first_client.get("/api/families").json()["code"] == "parent.locked"
    unlock(first_client, first_me)
    names = [f["name"] for f in first_client.get("/api/families").json()]
    assert names == ["Familie Test", "Familie Berger"]

    client, me = second
    assert me["operator"] is False
    unlock(client, me)
    assert client.get("/api/families").status_code == 404


def test_operator_flag_off_without_multi_family(client, parent):
    assert client.get("/api/auth/me").json()["operator"] is False
    assert client.get("/api/families").status_code == 404


def test_create_family_and_set_it_up(multi, first):
    client, me = first
    unlock(client, me)
    response = client.post("/api/families", json={"name": "Familie Kurz"}, headers=csrf(me))
    assert response.status_code == 201, response.text
    created = response.json()
    family = created["family"]
    assert (family["id"], family["accounts"], family["first"]) == (2, 0, False)
    assert family["invite_expires_at"] is not None
    invite = created["invite_path"].removeprefix("/setup?invite=")

    with TestClient(multi) as other:
        run_setup(other, **BERGER, invite=invite)
    listed = {f["id"]: f for f in client.get("/api/families").json()}
    assert listed[2]["accounts"] == 1
    assert listed[2]["invite_expires_at"] is None
    assert listed[2]["name"] == "Familie Berger"
    assert listed[1]["first"] is True


def test_renew_invite(multi, first):
    client, me = first
    unlock(client, me)
    old = client.post("/api/families", json={"name": "Neu"}, headers=csrf(me)).json()
    renewed = client.post("/api/families/2/invite", headers=csrf(me))
    assert renewed.status_code == 200, renewed.text
    new = renewed.json()["invite_path"]
    assert new != old["invite_path"]
    with TestClient(multi) as other:
        assert other.get(f"/api/setup/status?{old['invite_path'].split('?')[1]}").status_code == 404
        assert other.get(f"/api/setup/status?{new.split('?')[1]}").status_code == 200

    # Eingerichtete Familien brauchen keinen Link mehr, unbekannte gibt es nicht.
    assert client.post("/api/families/1/invite", headers=csrf(me)).json()["code"] == (
        "families.already_set_up"
    )
    assert client.post("/api/families/9/invite", headers=csrf(me)).status_code == 404


def test_suspend_from_parents_area(multi, second, first):
    first_client, first_me = first
    unlock(first_client, first_me)
    response = first_client.put(
        "/api/families/2/suspended", json={"suspended": True}, headers=csrf(first_me)
    )
    assert response.json()["suspended"] is True
    assert second[0].get("/api/auth/me").json()["code"] == "auth.family_suspended"

    response = first_client.put(
        "/api/families/1/suspended", json={"suspended": True}, headers=csrf(first_me)
    )
    assert response.json()["code"] == "families.first_not_suspendable"
    response = first_client.put(
        "/api/families/2/suspended", json={"suspended": False}, headers=csrf(first_me)
    )
    assert response.json()["suspended"] is False
    assert second[0].get("/api/auth/me").status_code == 200


def test_rename_shows_in_overview(multi, second, first):
    client, me = second
    unlock(client, me)
    response = client.put(
        "/api/parent/family",
        json={"name": "Oma und Opa", "default_language": "de", "timezone": "Europe/Berlin"},
        headers=csrf(me),
    )
    assert response.status_code == 200, response.text
    assert central.family(2).name == "Oma und Opa"
    assert central.family(1).name == "Familie Test"


def delete_family(client, me, family_id, name):
    return client.request(
        "DELETE", f"/api/families/{family_id}", json={"name": name}, headers=csrf(me)
    )


def test_delete_family_removes_everything(multi, second, first):
    first_client, first_me = first
    client, me = second
    unlock(client, me)
    member = client.post("/api/members", json=LENA, headers=csrf(me)).json()
    assert upload(client, me, member["id"], image_bytes()).status_code == 200
    db_name = central.family(2).db_name
    unlock(first_client, first_me)

    # Ohne den richtigen Namen passiert nichts.
    response = delete_family(first_client, first_me, 2, "Familie Falsch")
    assert response.status_code == 422
    assert response.json()["code"] == "families.name_mismatch"

    response = delete_family(first_client, first_me, 2, " familie berger ")
    assert response.status_code == 204
    assert [f["id"] for f in first_client.get("/api/families").json()] == [1]
    assert central.family_for_email(BERGER["email"]) is None
    assert not (UPLOAD_DIR / "f2").exists()
    admin = create_engine(get_settings().database_url("postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        exists = conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": db_name})
    admin.dispose()
    assert exists is None
    # Die Familie ist abgemeldet, die E-Mail-Adresse wieder frei.
    assert client.get("/api/auth/me").status_code in (401, 403)
    assert first_client.get("/api/auth/me").status_code == 200


def test_first_family_cannot_be_deleted(multi, second, first):
    first_client, first_me = first
    unlock(first_client, first_me)

    response = delete_family(first_client, first_me, 1, SETUP_DATA["family_name"])
    assert response.json()["code"] == "families.first_not_deletable"
    response = delete_family(first_client, first_me, 9, "Gibt es nicht")
    assert response.json()["code"] == "families.not_found"
    # Nur der Betreiber darf löschen.
    client, me = second
    unlock(client, me)
    assert delete_family(client, me, 2, "Familie Berger").status_code == 404
    assert central.family(2) is not None
