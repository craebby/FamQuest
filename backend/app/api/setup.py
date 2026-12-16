from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import exists, select, text
from sqlalchemy.orm import Session

from app import central, tenancy
from app.auth import check_origin, me_response, start_session
from app.config import get_settings
from app.db import SessionLocal
from app.demo import PIN as DEMO_PIN
from app.errors import ApiError
from app.logs import logger
from app.models import Family, User
from app.schemas import Email, FamilyName, LanguageCode, MeResponse, Password, Pin, Timezone
from app.security import hash_secret

router = APIRouter(prefix="/setup", tags=["setup"])

# Beliebige, feste Zahl für pg_advisory_xact_lock: serialisiert gleichzeitige Setup-Versuche.
_SETUP_LOCK_ID = 7_300_001


class DemoInfo(BaseModel):
    """Öffentliche Demo: Sprache der Beispielfamilie, Eltern-PIN und Abstand der Resets."""

    language: str
    pin: str
    reset_minutes: int


class SetupStatus(BaseModel):
    setup_required: bool
    demo: DemoInfo | None = None


class SetupRequest(BaseModel):
    language: LanguageCode
    family_name: FamilyName
    email: Email
    password: Password
    pin: Pin
    timezone: Timezone = "Europe/Berlin"
    # Einladungslink einer neuen Familie (nur bei MULTI_FAMILY).
    invite: str | None = Field(default=None, max_length=100)


def _setup_done(db: Session) -> bool:
    return db.scalar(select(exists().select_from(User)))


def _family_of_invite(invite: str | None) -> int:
    """Mehrere Familien: Ein Einladungslink richtet eine neue Familie ein, sonst die erste."""
    if not invite:
        return tenancy.FIRST
    info = central.family_for_invite(invite) if get_settings().multi_family else None
    if info is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "setup.invite_invalid")
    return info.id


@router.get("/status")
def setup_status(invite: str | None = None) -> SetupStatus:
    settings = get_settings()
    demo = None
    if settings.demo_mode:
        demo = DemoInfo(
            language=settings.demo_mode, pin=DEMO_PIN, reset_minutes=settings.demo_reset_minutes
        )
    with tenancy.family_scope(_family_of_invite(invite)), SessionLocal() as db:
        return SetupStatus(setup_required=not _setup_done(db), demo=demo)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(check_origin)],
)
def run_setup(body: SetupRequest, request: Request, response: Response) -> MeResponse:
    multi = get_settings().multi_family
    with tenancy.family_scope(_family_of_invite(body.invite)), SessionLocal() as db:
        db.execute(text("SELECT pg_advisory_xact_lock(:id)"), {"id": _SETUP_LOCK_ID})
        # Sperre der Registrierung: Sobald ein Konto existiert, ist das Setup dauerhaft zu.
        if _setup_done(db) or db.scalar(select(exists().select_from(Family))):
            raise ApiError(status.HTTP_409_CONFLICT, "setup.already_done")
        if multi and central.email_taken(body.email, tenancy.current()):
            raise ApiError(status.HTTP_409_CONFLICT, "setup.email_taken")

        db.add(
            Family(
                name=body.family_name,
                default_language=body.language,
                timezone=body.timezone,
                parent_pin_hash=hash_secret(body.pin),
                pin_enabled=True,
            )
        )
        user = User(email=body.email, password_hash=hash_secret(body.password), role="admin")
        db.add(user)
        auth_session = start_session(db, request, response, user)
        db.commit()
        if multi:
            central.register_account(body.email, tenancy.current(), body.family_name)
            central.use_invite(tenancy.current())
        logger.info(
            "Einrichtung abgeschlossen: Konto %s angelegt, Familie %s, Registrierung gesperrt",
            user.id,
            tenancy.current(),
        )
        return me_response(db, auth_session)
