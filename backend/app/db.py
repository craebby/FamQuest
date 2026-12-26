import threading
from collections.abc import Iterator

from fastapi import status
from sqlalchemy import Engine, MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

# Einheitliche Constraint-Namen, damit Alembic-Migrationen stabil bleiben.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


# Datenbank der ersten (bzw. einzigen) Familie.
engine = create_engine(get_settings().database_url(), pool_pre_ping=True)
_first_sessions = sessionmaker(bind=engine, expire_on_commit=False)

# Weitere Familien (MULTI_FAMILY): je Datenbank eine kleine Engine, beim ersten Zugriff angelegt.
_engines: dict[str, Engine] = {}
_engines_lock = threading.Lock()


def engine_for(db_name: str) -> Engine:
    with _engines_lock:
        if db_name not in _engines:
            url = get_settings().database_url(db_name)
            _engines[db_name] = create_engine(
                url, pool_pre_ping=True, pool_size=2, max_overflow=5, pool_recycle=1800
            )
        return _engines[db_name]


def forget_engine(db_name: str) -> None:
    """Verbindungen einer gelöschten Familie schließen."""
    with _engines_lock:
        engine_ = _engines.pop(db_name, None)
    if engine_ is not None:
        engine_.dispose()


def current_engine() -> Engine:
    """Engine der Familie, die gerade dran ist (siehe app.tenancy)."""
    from app import central, tenancy

    family_id = tenancy.current()
    if family_id == tenancy.FIRST or not get_settings().multi_family:
        return engine
    info = central.family(family_id)
    if info is None:
        raise UnknownFamily(family_id)
    return engine_for(info.db_name)


class UnknownFamily(LookupError):
    pass


def SessionLocal() -> Session:  # noqa: N802  (hieß früher so und wird überall so benutzt)
    """Neue Session für die Datenbank der aktuellen Familie."""
    if current_engine() is engine:
        return _first_sessions()
    return Session(bind=current_engine(), expire_on_commit=False)


def get_db() -> Iterator[Session]:
    settings = get_settings()
    if settings.multi_family:
        from app import central, tenancy
        from app.errors import ApiError

        info = central.family(tenancy.current())
        if info is None:
            raise ApiError(status.HTTP_401_UNAUTHORIZED, "auth.not_authenticated")
        if info.suspended:
            raise ApiError(status.HTTP_403_FORBIDDEN, "auth.family_suspended")
    with SessionLocal() as session:
        yield session
