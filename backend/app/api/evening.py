"""Abendmodus für die ganze Familie (Schalter im Elternbereich); ob er gerade gilt, berechnet der
Server in der Zeitzone der Familie (siehe app/evening.py)."""

import datetime as dt

from fastapi import APIRouter
from pydantic import BaseModel

from app.auth import CurrentSession, DbSession, ParentSession, get_family
from app.evening import evening
from app.models import Family
from app.today import family_now

router = APIRouter(prefix="/evening", tags=["evening"])


class EveningOut(BaseModel):
    enabled: bool
    # Gerade Abend (unabhängig vom Schalter, damit der Elternbereich es zeigen kann).
    active: bool
    # Bis dahin gilt `active`; danach fragt das Display neu.
    until: dt.datetime


class EveningIn(BaseModel):
    enabled: bool


def _out(family: Family) -> EveningOut:
    now = evening(family, family_now(family))
    return EveningOut(enabled=family.evening_mode, active=now.active, until=now.until)


@router.get("")
def get_evening(_: CurrentSession, db: DbSession) -> EveningOut:
    return _out(get_family(db))


@router.put("")
def set_evening(body: EveningIn, _: ParentSession, db: DbSession) -> EveningOut:
    family = get_family(db)
    family.evening_mode = body.enabled
    db.commit()
    return _out(family)
