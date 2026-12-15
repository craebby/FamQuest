from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel
from sqlalchemy import select

from app import central, tenancy
from app.auth import (
    CurrentSession,
    DbSession,
    check_origin,
    client_ip,
    end_session,
    me_response,
    start_session,
)
from app.config import get_settings
from app.db import SessionLocal
from app.errors import ApiError
from app.logs import logger
from app.models import User
from app.schemas import Email, MeResponse
from app.security import hash_secret, login_limiter, needs_rehash, verify_secret

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    email: Email
    password: str


@router.post("/login", dependencies=[Depends(check_origin)])
def login(body: LoginRequest, request: Request, response: Response) -> MeResponse:
    limit_keys = (f"ip:{client_ip(request)}", f"email:{body.email}")
    if login_limiter.is_blocked(*limit_keys):
        logger.warning("Anmeldung gesperrt: zu viele Fehlversuche (von %s)", client_ip(request))
        raise ApiError(status.HTTP_429_TOO_MANY_REQUESTS, "auth.rate_limited")

    # Mehrere Familien: Die E-Mail-Adresse entscheidet, in welcher Datenbank das Konto liegt.
    family = tenancy.FIRST
    if get_settings().multi_family:
        family = central.family_for_email(body.email)
    with tenancy.family_scope(family or tenancy.FIRST), SessionLocal() as db:
        user = (
            db.scalars(select(User).where(User.email == body.email)).one_or_none()
            if family is not None
            else None
        )
        if not verify_secret(user.password_hash if user else None, body.password):
            login_limiter.record_failure(*limit_keys)
            logger.warning(
                "Anmeldung fehlgeschlagen: %s (von %s)",
                f"falsches Passwort für Konto {user.id}"
                if user
                else "kein Konto mit dieser E-Mail",
                client_ip(request),
            )
            logger.debug("Fehlgeschlagene Anmeldung mit E-Mail %r", body.email)
            raise ApiError(status.HTTP_401_UNAUTHORIZED, "auth.invalid_credentials")

        assert user is not None
        login_limiter.reset(f"email:{body.email}")
        if get_settings().multi_family:
            info = central.family(tenancy.current())
            if info is None or info.suspended:
                logger.warning("Anmeldung abgelehnt: Familie %s ist gesperrt", tenancy.current())
                raise ApiError(status.HTTP_403_FORBIDDEN, "auth.family_suspended")
        if needs_rehash(user.password_hash):
            user.password_hash = hash_secret(body.password)
        auth_session = start_session(db, request, response, user)
        db.commit()
        logger.info(
            "Anmeldung: Konto %s, Familie %s (von %s)",
            user.id,
            tenancy.current(),
            client_ip(request),
        )
        return me_response(db, auth_session)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(auth_session: CurrentSession, response: Response, db: DbSession) -> None:
    end_session(db, response, auth_session)
    db.commit()
    logger.info("Abmeldung: Konto %s", auth_session.user_id)


@router.get("/me")
def me(auth_session: CurrentSession, db: DbSession) -> MeResponse:
    return me_response(db, auth_session)
