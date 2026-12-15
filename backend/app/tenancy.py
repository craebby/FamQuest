"""Welche Familie gerade dran ist (Phase 17, nur bei MULTI_FAMILY).

Jede Anfrage gehört zu genau einer Familie. Woran man sie erkennt, steht im Cookie bzw. im
API-Schlüssel selbst: Session-Cookies anderer Familien beginnen mit `f<Nummer>.`, API-Schlüssel mit
`fq<Nummer>_`. Ohne Kennung ist es die erste Familie; so gelten bisherige Cookies und Schlüssel
weiter, und ohne MULTI_FAMILY ändert sich nichts.

Die Familie steht in einer ContextVar. Eine kleine ASGI-Middleware setzt sie vor jeder Anfrage;
FastAPI gibt den Kontext an die Threads der synchronen Endpunkte weiter. Hintergrundjobs und die
Kommandozeile setzen sie mit `family_scope`.
"""

import re
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

from starlette.types import ASGIApp, Receive, Scope, Send

from app.config import get_settings

# Die bestehende Datenbank ist die erste Familie.
FIRST = 1

_current: ContextVar[int] = ContextVar("famquest_family", default=FIRST)

_COOKIE = re.compile(r"^f(\d{1,9})\.(.+)$")
_API_KEY = re.compile(r"^fq(\d{1,9})_")


def current() -> int:
    return _current.get()


@contextmanager
def family_scope(family_id: int) -> Iterator[None]:
    token = _current.set(family_id)
    try:
        yield
    finally:
        _current.reset(token)


def cookie_value(token: str) -> str:
    """Session-Cookie mit der Familie davor; die erste Familie bleibt ohne Kennung."""
    family_id = current()
    return token if family_id == FIRST else f"f{family_id}.{token}"


def split_cookie(value: str) -> tuple[int, str]:
    match = _COOKIE.match(value)
    return (int(match[1]), match[2]) if match else (FIRST, value)


def api_key_prefix() -> str:
    family_id = current()
    return "fq_" if family_id == FIRST else f"fq{family_id}_"


def family_of_api_key(value: str) -> int:
    match = _API_KEY.match(value)
    return int(match[1]) if match else FIRST


def upload_dir() -> Path:
    """Uploads der ersten Familie bleiben, wo sie waren; jede weitere hat einen eigenen Ordner."""
    base = get_settings().upload_dir
    family_id = current()
    return base if family_id == FIRST else base / f"f{family_id}"


def _family_of_request(scope: Scope) -> int:
    headers = {key.decode("latin-1"): value.decode("latin-1") for key, value in scope["headers"]}
    scheme, _, bearer = headers.get("authorization", "").partition(" ")
    if scheme.lower() == "bearer" and bearer.strip():
        return family_of_api_key(bearer.strip())
    query = scope.get("query_string", b"").decode("latin-1")
    key = re.search(r"(?:^|&)key=([^&]+)", query)
    if key:
        return family_of_api_key(key[1])
    from app.auth import SESSION_COOKIE

    for part in headers.get("cookie", "").split(";"):
        name, _, value = part.strip().partition("=")
        if name == SESSION_COOKIE:
            return split_cookie(value)[0]
    return FIRST


class FamilyMiddleware:
    """Setzt die Familie der Anfrage, bevor irgendetwas anderes läuft."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        with family_scope(_family_of_request(scope)):
            await self.app(scope, receive, send)
