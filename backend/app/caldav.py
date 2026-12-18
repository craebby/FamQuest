"""Kalender per CalDAV: Apple iCloud, aber auch Nextcloud und andere CalDAV-Server.

Angemeldet wird mit Benutzername und Passwort, bei iCloud mit der Apple-ID und einem
app-spezifischen Passwort (appleid.apple.com → „Anmelden und Sicherheit“). Das Passwort liegt
verschlüsselt in `CalendarConnection.refresh_token`, die Adresse des Servers in `server_url`.

Ein Termin ist bei CalDAV eine Datei (VCALENDAR) unter einer Adresse im Kalender. In FamQuest
heißt ein Vorkommen `<Adresse>#<Vorkommen>` (siehe ics_feed.occurrence_key). Bei Serien ändert
FamQuest nur das eine Vorkommen: Es bekommt einen eigenen VEVENT mit RECURRENCE-ID, gelöscht wird
es per EXDATE.
"""

import copy
import datetime as dt
import uuid
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo

import httpx2 as httpx
import icalendar

from app import ics_feed
from app.crypto import DecryptError, decrypt
from app.logs import logger
from app.models import CalendarConnection

PROVIDER = "caldav"
ICLOUD_URL = "https://caldav.icloud.com/"
TIMEOUT_SECONDS = 20
MAX_REDIRECTS = 5
MAX_BYTES = 20 * 1024 * 1024

# Tests setzen hier einen httpx-Transport ein (z. B. einen echten Radicale-Server per WSGI).
transport: httpx.BaseTransport | None = None

NS = {
    "d": "DAV:",
    "c": "urn:ietf:params:xml:ns:caldav",
    "cs": "http://calendarserver.org/ns/",
    "a": "http://apple.com/ns/ical/",
}


class CalDavError(Exception):
    """Fehler beim Server; `code` wird übersetzt angezeigt."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Account:
    url: str
    username: str
    password: str

    @classmethod
    def of(cls, connection: CalendarConnection) -> "Account":
        try:
            password = decrypt(connection.refresh_token or "")
        except DecryptError as exc:
            raise CalDavError("calendar.caldav_auth") from exc
        return cls(connection.server_url or ICLOUD_URL, connection.account_email, password)


@dataclass(frozen=True)
class CalendarInfo:
    url: str
    name: str
    writable: bool


@dataclass(frozen=True)
class Resource:
    href: str
    etag: str | None
    data: bytes


def normalize_url(raw: str) -> str:
    """Nur https (oder http für den eigenen Server im Heimnetz), mit Host; endet auf „/“."""
    url = raw.strip() or ICLOUD_URL
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise CalDavError("calendar.caldav_invalid_url")
    return url if url.endswith("/") else f"{url}/"


def _site(host: str | None) -> str:
    """Die Domain ohne Unterdomains (p42-caldav.icloud.com → icloud.com)."""
    labels = (host or "").lower().rstrip(".").split(".")
    return ".".join(labels[-2:])


def _may_follow(url: str, target: str) -> bool:
    """Das Passwort geht nur an dieselbe Domain und nie unverschlüsselt weiter.

    iCloud leitet von caldav.icloud.com auf pXX-caldav.icloud.com um; zu einem fremden Server
    wird die Anmeldung nicht mitgeschickt.
    """
    origin, goal = urlsplit(url), urlsplit(target)
    if origin.scheme == "https" and goal.scheme != "https":
        return False
    if origin.hostname == goal.hostname:
        return True
    return _site(origin.hostname) == _site(goal.hostname) and "." in (origin.hostname or "")


def _request(
    account: Account,
    method: str,
    url: str,
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> httpx.Response:
    """Mit Anmeldung, auch über Weiterleitungen hinweg (iCloud leitet auf pXX-caldav um)."""
    headers = {"Content-Type": "application/xml; charset=utf-8", **(headers or {})}
    try:
        with httpx.Client(timeout=TIMEOUT_SECONDS, transport=transport) as client:
            for _ in range(MAX_REDIRECTS + 1):
                response = client.request(
                    method,
                    url,
                    content=body,
                    headers=headers,
                    auth=(account.username, account.password),
                )
                location = response.headers.get("location")
                if response.status_code in (301, 302, 307, 308) and location:
                    target = urljoin(url, location)
                    if not _may_follow(url, target):
                        raise CalDavError("calendar.caldav_unreachable")
                    url = target
                    continue
                break
    except httpx.HTTPError as exc:
        logger.info("CalDAV %s nicht erreichbar: %s", urlsplit(url).hostname, type(exc).__name__)
        raise CalDavError("calendar.caldav_unreachable") from exc
    if response.status_code == 401:
        raise CalDavError("calendar.caldav_auth")
    if response.status_code == 403:
        raise CalDavError("calendar.caldav_forbidden")
    if response.status_code == 404:
        raise CalDavError("calendar.caldav_not_found")
    if response.status_code == 412:
        raise CalDavError("calendar.caldav_conflict")
    if response.status_code >= 400:
        logger.info("CalDAV %s: HTTP %s", method, response.status_code)
        raise CalDavError("calendar.caldav_failed")
    if len(response.content) > MAX_BYTES:
        raise CalDavError("calendar.caldav_failed")
    # Relative Adressen in Antworten gelten gegenüber der zuletzt angefragten.
    response.extensions["final_url"] = url
    return response


def _multistatus(response: httpx.Response) -> list[ET.Element]:
    try:
        root = ET.fromstring(response.content)
    except ET.ParseError as exc:
        raise CalDavError("calendar.caldav_failed") from exc
    return root.findall("d:response", NS)


def _href(response: httpx.Response, element: ET.Element | None) -> str | None:
    href = element.findtext("d:href", namespaces=NS) if element is not None else None
    return urljoin(response.extensions["final_url"], href.strip()) if href else None


def _ok_props(item: ET.Element) -> ET.Element | None:
    for propstat in item.findall("d:propstat", NS):
        if " 200 " in (propstat.findtext("d:status", namespaces=NS) or ""):
            return propstat.find("d:prop", NS)
    return None


def _propfind(account: Account, url: str, props: str, depth: str) -> httpx.Response:
    body = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav" '
        'xmlns:cs="http://calendarserver.org/ns/" xmlns:a="http://apple.com/ns/ical/">'
        f"<d:prop>{props}</d:prop></d:propfind>"
    ).encode()
    return _request(account, "PROPFIND", url, body, {"Depth": depth})


def _single_href(account: Account, url: str, prop: str, tag: str) -> str:
    response = _propfind(account, url, prop, "0")
    for item in _multistatus(response):
        props = _ok_props(item)
        found = props.find(tag, NS) if props is not None else None
        href = _href(response, found)
        if href:
            return href
    raise CalDavError("calendar.caldav_not_found")


def discover(account: Account) -> list[CalendarInfo]:
    """Prüft die Anmeldung und liefert die Kalender des Kontos (nur solche mit Terminen)."""
    principal = _single_href(
        account, account.url, "<d:current-user-principal/>", "d:current-user-principal"
    )
    home = _single_href(account, principal, "<c:calendar-home-set/>", "c:calendar-home-set")
    response = _propfind(
        account,
        home,
        "<d:resourcetype/><d:displayname/><c:supported-calendar-component-set/>"
        "<d:current-user-privilege-set/>",
        "1",
    )
    calendars = []
    for item in _multistatus(response):
        props = _ok_props(item)
        url = _href(response, item)
        if props is None or url is None:
            continue
        kinds = props.find("d:resourcetype", NS)
        if kinds is None or kinds.find("c:calendar", NS) is None:
            continue
        components = props.find("c:supported-calendar-component-set", NS)
        if components is not None and len(components) > 0:
            names = {comp.get("name", "").upper() for comp in components}
            if "VEVENT" not in names:
                continue
        privileges = props.find("d:current-user-privilege-set", NS)
        writable = privileges is None or any(
            privileges.find(f".//d:{name}", NS) is not None
            for name in ("write", "write-content", "all", "bind")
        )
        name = (props.findtext("d:displayname", namespaces=NS) or "").strip()
        calendars.append(
            CalendarInfo(
                url=url,
                name=name[:255] or urlsplit(url).path.rstrip("/").split("/")[-1],
                writable=writable,
            )
        )
    return calendars


def ctag(account: Account, calendar_url: str) -> str | None:
    """Stand des Kalenders; ändert sich bei jeder Änderung (sonst None: immer neu laden)."""
    response = _propfind(account, calendar_url, "<cs:getctag/><d:sync-token/>", "0")
    for item in _multistatus(response):
        props = _ok_props(item)
        if props is None:
            continue
        value = props.findtext("cs:getctag", namespaces=NS) or props.findtext(
            "d:sync-token", namespaces=NS
        )
        if value:
            return value.strip()
    return None


def _utc(moment: dt.datetime) -> str:
    return moment.astimezone(dt.UTC).strftime("%Y%m%dT%H%M%SZ")


def resources_between(
    account: Account, calendar_url: str, start: dt.datetime, end: dt.datetime
) -> list[Resource]:
    """Alle Termin-Dateien, die in den Zeitraum fallen (Serien als ganze Datei)."""
    body = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">'
        "<d:prop><d:getetag/><c:calendar-data/></d:prop>"
        '<c:filter><c:comp-filter name="VCALENDAR"><c:comp-filter name="VEVENT">'
        f'<c:time-range start="{_utc(start)}" end="{_utc(end)}"/>'
        "</c:comp-filter></c:comp-filter></c:filter></c:calendar-query>"
    ).encode()
    response = _request(account, "REPORT", calendar_url, body, {"Depth": "1"})
    found = []
    for item in _multistatus(response):
        props = _ok_props(item)
        href = _href(response, item)
        data = props.findtext("c:calendar-data", namespaces=NS) if props is not None else None
        if href and data:
            etag = props.findtext("d:getetag", namespaces=NS)
            found.append(Resource(href=href, etag=etag, data=data.encode()))
    return found


def events_between(
    account: Account, calendar_url: str, window: tuple[dt.date, dt.date], tz: ZoneInfo
) -> list[dict]:
    """Termine im Zeitraum als Spalten von CalendarEvent; `external_id` ist Adresse#Vorkommen."""
    start = dt.datetime.combine(window[0], dt.time(), tzinfo=tz)
    end = dt.datetime.combine(window[1], dt.time(), tzinfo=tz)
    events: dict[str, dict] = {}
    for resource in resources_between(account, calendar_url, start, end):
        try:
            calendar = icalendar.Calendar.from_ical(resource.data)
            found = ics_feed.events_in(calendar, window, tz)
        except Exception:  # noqa: BLE001 – eine kaputte Datei soll den Rest nicht aufhalten
            logger.info("CalDAV-Termin nicht lesbar, übersprungen")
            continue
        for event in found:
            key = event["external_id"].rsplit("/", 1)[-1]
            event["external_id"] = f"{resource.href}#{key}"[:1024]
            events[event["external_id"]] = event
    return list(events.values())


# --- Schreiben ---------------------------------------------------------------------------


@dataclass(frozen=True)
class EventData:
    title: str
    location: str | None
    description: str | None
    all_day: bool
    # Ganztägig: Datum, Ende exklusiv; sonst Zeitpunkte mit Zeitzone.
    start: dt.date | dt.datetime
    end: dt.date | dt.datetime


def _apply(event: icalendar.Event, data: EventData, now: dt.datetime) -> None:
    for key in ("SUMMARY", "LOCATION", "DESCRIPTION", "DTSTART", "DTEND", "DURATION", "DTSTAMP"):
        if key in event:
            del event[key]
    event.add("SUMMARY", data.title)
    if data.location:
        event.add("LOCATION", data.location)
    if data.description:
        event.add("DESCRIPTION", data.description)
    if data.all_day:
        event.add("DTSTART", data.start)
        event.add("DTEND", data.end)
    else:
        event.add("DTSTART", data.start.astimezone(dt.UTC))
        event.add("DTEND", data.end.astimezone(dt.UTC))
    event.add("DTSTAMP", now)
    if "LAST-MODIFIED" in event:
        del event["LAST-MODIFIED"]
    event.add("LAST-MODIFIED", now)
    sequence = int(event.get("SEQUENCE", 0)) + 1
    if "SEQUENCE" in event:
        del event["SEQUENCE"]
    event.add("SEQUENCE", sequence)


def _put(account: Account, href: str, calendar: icalendar.Calendar, headers: dict) -> None:
    _request(
        account,
        "PUT",
        href,
        calendar.to_ical(),
        {"Content-Type": "text/calendar; charset=utf-8", **headers},
    )


def create(account: Account, calendar_url: str, data: EventData, now: dt.datetime) -> str:
    """Legt einen Termin an; liefert seine Adresse."""
    uid = f"{uuid.uuid4()}@famquest"
    calendar = icalendar.Calendar()
    calendar.add("PRODID", "-//FamQuest//DE")
    calendar.add("VERSION", "2.0")
    event = icalendar.Event()
    event.add("UID", uid)
    _apply(event, data, now)
    calendar.add_component(event)
    href = urljoin(calendar_url if calendar_url.endswith("/") else f"{calendar_url}/", f"{uid}.ics")
    _put(account, href, calendar, {"If-None-Match": "*"})
    return href


def _load(account: Account, href: str) -> tuple[icalendar.Calendar, str | None]:
    response = _request(account, "GET", href, headers={"Accept": "text/calendar"})
    try:
        return icalendar.Calendar.from_ical(response.content), response.headers.get("etag")
    except Exception as exc:  # noqa: BLE001
        raise CalDavError("calendar.caldav_failed") from exc


def _components(calendar: icalendar.Calendar) -> list[icalendar.Event]:
    return [part for part in calendar.subcomponents if part.name == "VEVENT"]


def _master(calendar: icalendar.Calendar) -> icalendar.Event:
    for event in _components(calendar):
        if "RECURRENCE-ID" not in event:
            return event
    raise CalDavError("calendar.event_gone")


def _override(calendar: icalendar.Calendar, key: str, tz: ZoneInfo) -> icalendar.Event | None:
    for event in _components(calendar):
        rid = event.get("RECURRENCE-ID")
        if rid is not None and ics_feed.occurrence_key(rid.dt, tz) == key:
            return event
    return None


def _original_start(master: icalendar.Event, key: str, tz: ZoneInfo) -> dt.date | dt.datetime:
    """Ursprünglicher Beginn des Vorkommens in der Zeitart der Serie."""
    if "T" in key:
        moment = dt.datetime.strptime(key, "%Y%m%dT%H%M%SZ").replace(tzinfo=dt.UTC)
        start = master["DTSTART"].dt
        if isinstance(start, dt.datetime) and start.tzinfo is None:
            return moment.astimezone(tz).replace(tzinfo=None)
        # In der Zeitzone der Serie, so wie DTSTART (manche Programme vergleichen wörtlich).
        if isinstance(start, dt.datetime):
            return moment.astimezone(start.tzinfo)
        return moment
    return dt.date.fromisoformat(key)


def split(external_id: str) -> tuple[str, str]:
    href, _, key = external_id.rpartition("#")
    if not href:
        raise CalDavError("calendar.event_gone")
    return href, key


def update(
    account: Account,
    external_id: str,
    recurring: bool,
    data: EventData,
    tz: ZoneInfo,
    now: dt.datetime,
) -> None:
    """Ändert den Termin bzw. bei Serien nur dieses eine Vorkommen."""
    href, key = split(external_id)
    calendar, etag = _load(account, href)
    if recurring:
        event = _override(calendar, key, tz)
        if event is None:
            master = _master(calendar)
            event = copy.deepcopy(master)
            for name in ("RRULE", "RDATE", "EXDATE", "RECURRENCE-ID"):
                while name in event:
                    del event[name]
            event.add("RECURRENCE-ID", _original_start(master, key, tz))
            calendar.add_component(event)
    else:
        event = _master(calendar)
    _apply(event, data, now)
    _put(account, href, calendar, {"If-Match": etag} if etag else {})


def delete(account: Account, external_id: str, recurring: bool, tz: ZoneInfo) -> None:
    """Löscht den Termin bzw. bei Serien nur dieses eine Vorkommen (EXDATE)."""
    href, key = split(external_id)
    if not recurring:
        _request(account, "DELETE", href)
        return
    calendar, etag = _load(account, href)
    override = _override(calendar, key, tz)
    if override is not None:
        calendar.subcomponents.remove(override)
    master = _master(calendar)
    master.add("EXDATE", _original_start(master, key, tz))
    _put(account, href, calendar, {"If-Match": etag} if etag else {})
