"""Eigene Apps und Links: Webseiten (Druckstation, Mealie, Server-Übersicht …), die am Display und
in der Küchenansicht als eigene Seite eingebettet werden (`/apps/1`, …), nie als Pop-up.

Lesen geht ohne PIN (die Leiste zeigt das Symbol nur, wenn es Apps gibt), Ändern mit Eltern-PIN.
"""

from typing import Annotated, Literal

from fastapi import APIRouter
from pydantic import AfterValidator, BaseModel, Field, StringConstraints
from pydantic_core import PydanticCustomError

from app.auth import CurrentSession, DbSession, ParentSession, get_family
from app.demo_mode import NotInDemo
from app.models import Family

router = APIRouter(prefix="/apps", tags=["apps"])

MAX_APPS = 8
# Symbole wie APP_ICONS im Frontend (frontend/src/pages/apps/icons.ts).
AppIcon = Literal[
    "printer",
    "label",
    "receipt",
    "horse-face",
    "unicorn",
    "teddy-bear",
    "artist-palette",
    "camera",
    "memo",
    "sparkles",
    "globe-with-meridians",
    "house",
    "desktop-computer",
    "bar-chart",
    "cook",
    "books",
    "clapper-board",
    "television",
    "musical-notes",
    "video-game",
    "puzzle-piece",
    "robot",
]

AppName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]


def _url(value: str) -> str:
    if not value.startswith(("http://", "https://")) or " " in value or len(value) < 10:
        raise PydanticCustomError("validation.invalid_url", "invalid url")
    return value


AppUrl = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=300), AfterValidator(_url)
]


class App(BaseModel):
    name: AppName
    url: AppUrl
    icon: AppIcon = "globe-with-meridians"


class AppsIn(BaseModel):
    apps: Annotated[list[App], Field(max_length=MAX_APPS)]


def apps_of(family: Family) -> list[App]:
    apps = []
    for raw in family.apps or []:
        try:
            apps.append(App.model_validate(raw))
        except ValueError:
            continue  # z. B. ein Symbol, das es nicht mehr gibt
    return apps


@router.get("")
def get_apps(_: CurrentSession, db: DbSession) -> list[App]:
    return apps_of(get_family(db))


@router.put("", dependencies=[NotInDemo])
def set_apps(body: AppsIn, _: ParentSession, db: DbSession) -> list[App]:
    family = get_family(db)
    family.apps = [app.model_dump() for app in body.apps] or None
    db.commit()
    return apps_of(family)
