"""Familien anlegen und Datenbanken migrieren (Phase 17, MULTI_FAMILY).

Beim Start des Containers läuft `python -m app.cli migrate`: Ohne MULTI_FAMILY migriert das nur die
eine Datenbank wie bisher. Mit MULTI_FAMILY legt es zusätzlich die zentrale Datenbank an, trägt die
bestehende Datenbank als erste Familie ein (mit ihren Konten) und migriert danach jede Familie.
"""

import datetime as dt
import shutil
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, delete, select, text

from app import central, tenancy
from app.config import get_settings
from app.logs import logger
from app.security import new_token, token_hash

BACKEND_DIR = Path(__file__).resolve().parents[1]
INVITE_LIFETIME = dt.timedelta(days=7)


def alembic_config(section: str = "alembic", database: str | None = None) -> Config:
    config = Config(BACKEND_DIR / "alembic.ini", ini_section=section)
    config.attributes["configure_logger"] = False
    if database is not None:
        config.attributes["database_url"] = get_settings().database_url(database)
    return config


def create_database(name: str) -> bool:
    """Datenbank anlegen, falls es sie noch nicht gibt. True, wenn sie neu ist."""
    admin = create_engine(get_settings().database_url("postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as conn:
            exists = conn.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": name}
            )
            if exists:
                return False
            # Namen bildet FamQuest selbst (<POSTGRES_DB>_f<Nummer>), nie aus einer Eingabe.
            conn.execute(text(f'CREATE DATABASE "{name}"'))
            return True
    finally:
        admin.dispose()


def migrate_family(db_name: str) -> None:
    command.upgrade(alembic_config(database=db_name), "head")


def _register_first_family() -> None:
    """Die bestehende Datenbank wird die erste Familie, mit allen ihren Konten."""
    from app.db import SessionLocal
    from app.models import Family, User

    with central.central_session() as db:
        if db.get(central.CentralFamily, tenancy.FIRST) is not None:
            return
        with tenancy.family_scope(tenancy.FIRST), SessionLocal() as family_db:
            name = family_db.scalar(select(Family.name)) or "FamQuest"
            emails = list(family_db.scalars(select(User.email)))
        db.add(
            central.CentralFamily(id=tenancy.FIRST, name=name, db_name=get_settings().postgres_db)
        )
        db.flush()
        # Die Nummern weiterer Familien zählen ab 2.
        db.execute(text("SELECT setval(pg_get_serial_sequence('families', 'id'), 1)"))
        for email in emails:
            db.merge(central.Account(email=email.lower(), family_id=tenancy.FIRST))
        db.commit()
    logger.info("Erste Familie eingetragen: %s (%d Konten)", name, len(emails))


def migrate_all() -> None:
    settings = get_settings()
    logger.info("Datenbank-Migrationen: erste Familie")
    migrate_family(settings.postgres_db)
    if not settings.multi_family:
        return
    if create_database(settings.central_db):
        logger.info("Zentrale Datenbank %s angelegt", settings.central_db)
    command.upgrade(alembic_config("central"), "head")
    _register_first_family()
    for family in central.families():
        if family.id != tenancy.FIRST:
            logger.info("Datenbank-Migrationen: Familie %s (%s)", family.id, family.name)
            create_database(family.db_name)
            migrate_family(family.db_name)


def create_family(name: str) -> tuple[central.FamilyInfo, str]:
    """Neue Familie mit eigener Datenbank und Einladungslink zum Einrichten (7 Tage gültig)."""
    settings = get_settings()
    if not settings.multi_family:
        raise RuntimeError("MULTI_FAMILY ist aus")
    invite = new_token()
    with central.central_session() as db:
        row = central.CentralFamily(
            name=name,
            db_name=f"pending-{new_token()[:16]}",
            invite_hash=token_hash(invite),
            invite_expires_at=dt.datetime.now(dt.UTC) + INVITE_LIFETIME,
        )
        db.add(row)
        db.flush()
        row.db_name = f"{settings.postgres_db}_f{row.id}"
        db.commit()
        info = central.FamilyInfo(row.id, row.name, row.db_name, row.suspended)
    create_database(info.db_name)
    migrate_family(info.db_name)
    logger.info("Familie %s angelegt: %s (%s)", info.id, info.name, info.db_name)
    return info, invite


class AlreadySetUp(Exception):
    pass


def new_invite(family_id: int) -> str:
    """Neuer Einladungslink für eine Familie, die noch nicht eingerichtet ist."""
    invite = new_token()
    with central.central_session() as db:
        row = db.get(central.CentralFamily, family_id)
        if row is None:
            raise LookupError(family_id)
        has_accounts = db.scalar(
            select(central.Account.email).where(central.Account.family_id == family_id).limit(1)
        )
        if has_accounts is not None:
            raise AlreadySetUp(family_id)
        row.invite_hash = token_hash(invite)
        row.invite_expires_at = dt.datetime.now(dt.UTC) + INVITE_LIFETIME
        db.commit()
    return invite


def set_suspended(family_id: int, suspended: bool) -> None:
    if family_id == tenancy.FIRST and suspended:
        raise ValueError("Die erste Familie lässt sich nicht sperren")
    with central.central_session() as db:
        row = db.get(central.CentralFamily, family_id)
        if row is None:
            raise LookupError(family_id)
        row.suspended = suspended
        db.commit()
    central.forget(family_id)


def delete_family(family_id: int) -> central.FamilyInfo:
    """Familie endgültig löschen: Eintrag, Konten, Datenbank und Uploads. Endgültig."""
    from app.db import forget_engine

    if family_id == tenancy.FIRST:
        raise ValueError("Die erste Familie lässt sich nicht löschen")
    with central.central_session() as db:
        row = db.get(central.CentralFamily, family_id)
        if row is None:
            raise LookupError(family_id)
        info = central.FamilyInfo(row.id, row.name, row.db_name, row.suspended)
        db.execute(delete(central.Account).where(central.Account.family_id == family_id))
        db.delete(row)
        db.commit()
    central.forget(family_id)
    forget_engine(info.db_name)
    admin = create_engine(get_settings().database_url("postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as conn:
            # Namen bildet FamQuest selbst (<POSTGRES_DB>_f<Nummer>), nie aus einer Eingabe.
            conn.execute(text(f'DROP DATABASE IF EXISTS "{info.db_name}" WITH (FORCE)'))
    finally:
        admin.dispose()
    shutil.rmtree(get_settings().upload_dir / f"f{family_id}", ignore_errors=True)
    logger.info("Familie %s gelöscht: %s (%s)", info.id, info.name, info.db_name)
    return info


def invite_url(invite: str) -> str:
    base = get_settings().public_url.rstrip("/")
    return f"{base}/setup?invite={invite}"


def for_each_family(job) -> None:
    """Hintergrundjob (Kalender, Mealie) der Reihe nach für jede aktive Familie."""
    if not get_settings().multi_family:
        job()
        return
    for family in central.families():
        if family.suspended:
            continue
        try:
            with tenancy.family_scope(family.id):
                job()
        except Exception:
            # Eine kaputte Familie hält die anderen nicht auf.
            logger.exception("Hintergrundjob für Familie %s fehlgeschlagen", family.id)
