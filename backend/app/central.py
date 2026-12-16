"""Zentrale Familien- und Kontenliste (Phase 17, nur bei MULTI_FAMILY).

Sie liegt in einer eigenen Datenbank (`<POSTGRES_DB>_central`) und kennt nur das Nötigste:
welche Familien es gibt, in welcher Datenbank sie liegen, ob sie gesperrt sind, und welche
E-Mail-Adresse zu welcher Familie gehört. Passwörter, Sessions und alle Daten bleiben in der
Datenbank der Familie.
"""

import datetime as dt
import threading
import time
from dataclasses import dataclass
from functools import cache

from sqlalchemy import (
    Boolean,
    DateTime,
    Engine,
    ForeignKey,
    Integer,
    MetaData,
    String,
    create_engine,
    func,
    select,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.config import get_settings
from app.db import NAMING_CONVENTION

# Wie lange eine Anfrage die Angaben einer Familie (Datenbank, gesperrt) aus dem Speicher nimmt.
CACHE_SECONDS = 30.0


class CentralBase(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class CentralFamily(CentralBase):
    __tablename__ = "families"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    db_name: Mapped[str] = mapped_column(String(63), unique=True)
    suspended: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    # Einladung zum Einrichten: nur der Hash, gültig bis `invite_expires_at`.
    invite_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    invite_expires_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))


class Account(CentralBase):
    __tablename__ = "accounts"

    # Immer kleingeschrieben, wie in der Datenbank der Familie.
    email: Mapped[str] = mapped_column(String(254), primary_key=True)
    family_id: Mapped[int] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"))


@dataclass(frozen=True)
class FamilyInfo:
    id: int
    name: str
    db_name: str
    suspended: bool


@cache
def central_engine() -> Engine:
    settings = get_settings()
    return create_engine(
        settings.database_url(settings.central_db), pool_pre_ping=True, pool_size=2
    )


def central_session() -> Session:
    return sessionmaker(bind=central_engine(), expire_on_commit=False)()


def _info(row: CentralFamily) -> FamilyInfo:
    return FamilyInfo(id=row.id, name=row.name, db_name=row.db_name, suspended=row.suspended)


_cache: dict[int, tuple[float, FamilyInfo | None]] = {}
_cache_lock = threading.Lock()


def family(family_id: int) -> FamilyInfo | None:
    """Angaben zu einer Familie, kurz zwischengespeichert (jede Anfrage fragt danach)."""
    now = time.monotonic()
    with _cache_lock:
        cached = _cache.get(family_id)
    if cached is not None and now - cached[0] < CACHE_SECONDS:
        return cached[1]
    with central_session() as db:
        row = db.get(CentralFamily, family_id)
        info = _info(row) if row else None
    with _cache_lock:
        _cache[family_id] = (now, info)
    return info


def forget(family_id: int | None = None) -> None:
    """Zwischenspeicher leeren, z. B. nach dem Sperren."""
    with _cache_lock:
        if family_id is None:
            _cache.clear()
        else:
            _cache.pop(family_id, None)


def families() -> list[FamilyInfo]:
    with central_session() as db:
        return [_info(row) for row in db.scalars(select(CentralFamily).order_by(CentralFamily.id))]


def family_for_email(email: str) -> int | None:
    with central_session() as db:
        return db.scalar(select(Account.family_id).where(Account.email == email.lower()))


def email_taken(email: str, family_id: int) -> bool:
    """Gehört die Adresse schon zu einer anderen Familie?"""
    owner = family_for_email(email)
    return owner is not None and owner != family_id


def register_account(email: str, family_id: int, family_name: str | None = None) -> None:
    """Konto eintragen; beim Einrichten kommt der Name der Familie für die Übersicht mit."""
    with central_session() as db:
        if family_name is not None and (row := db.get(CentralFamily, family_id)) is not None:
            row.name = family_name
        account = db.get(Account, email.lower())
        if account is None:
            db.add(Account(email=email.lower(), family_id=family_id))
        else:
            account.family_id = family_id
        db.commit()
    forget(family_id)


def rename(family_id: int, name: str) -> None:
    with central_session() as db:
        row = db.get(CentralFamily, family_id)
        if row is not None and row.name != name:
            row.name = name
            db.commit()
    forget(family_id)


def family_for_invite(invite: str) -> FamilyInfo | None:
    """Familie zu einem gültigen Einladungslink (nicht abgelaufen, nicht gesperrt)."""
    from app.security import token_hash

    with central_session() as db:
        row = db.scalar(
            select(CentralFamily).where(
                CentralFamily.invite_hash == token_hash(invite),
                CentralFamily.invite_expires_at > func.now(),
                CentralFamily.suspended.is_(False),
            )
        )
        return _info(row) if row else None


def use_invite(family_id: int) -> None:
    """Nach dem Einrichten gilt der Link nicht mehr."""
    with central_session() as db:
        row = db.get(CentralFamily, family_id)
        if row is not None:
            row.invite_hash = None
            row.invite_expires_at = None
            db.commit()


@dataclass(frozen=True)
class FamilyOverview:
    id: int
    name: str
    suspended: bool
    created_at: dt.datetime
    accounts: int
    # Offene Einladung: gültig bis (None = keine oder abgelaufen).
    invite_expires_at: dt.datetime | None


def overview() -> list[FamilyOverview]:
    """Alle Familien für die Verwaltung, mit Zahl der Konten und offener Einladung."""
    accounts = (
        select(Account.family_id, func.count().label("count"))
        .group_by(Account.family_id)
        .subquery()
    )
    query = (
        select(CentralFamily, func.coalesce(accounts.c.count, 0))
        .outerjoin(accounts, accounts.c.family_id == CentralFamily.id)
        .order_by(CentralFamily.id)
    )
    now = dt.datetime.now(dt.UTC)
    with central_session() as db:
        return [
            FamilyOverview(
                id=row.id,
                name=row.name,
                suspended=row.suspended,
                created_at=row.created_at,
                accounts=count,
                invite_expires_at=(
                    row.invite_expires_at
                    if row.invite_hash and row.invite_expires_at and row.invite_expires_at > now
                    else None
                ),
            )
            for row, count in db.execute(query)
        ]
