from datetime import datetime, timedelta
from typing import Annotated, Literal
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from fastapi import APIRouter, BackgroundTasks, Request, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import delete, exists, func, select

from app import caldav, google, ics_feed
from app.auth import (
    SESSION_COOKIE,
    CurrentSession,
    DbSession,
    ParentSession,
    get_family,
    unlock_parent_area,
    utcnow,
)
from app.calendar_colors import COLOR_IDS, ColorRules
from app.calendar_sync import (
    clear_events,
    refresh_caldav_calendars,
    refresh_calendar_list,
    store_feed,
    sync_all,
    window_for,
)
from app.config import get_settings
from app.crypto import encrypt
from app.demo_mode import NotInDemo
from app.errors import ApiError
from app.holidays import REGIONS
from app.logs import logger
from app.models import (
    AuthSession,
    Calendar,
    CalendarColorRule,
    CalendarConnection,
    FamilyMember,
    OAuthState,
)
from app.schemas import FamilyColor
from app.security import new_token, token_hash

router = APIRouter(prefix="/calendar", tags=["calendar"])

# So lange darf die Anmeldung bei Google dauern.
STATE_LIFETIME = timedelta(minutes=10)
# Nach der Rückkehr von Google landen die Eltern wieder hier.
PARENTS_PAGE = "/parents/connections"


class ColorRule(BaseModel):
    color_id: Literal[COLOR_IDS]  # type: ignore[valid-type]
    # None = Termine dieser Farbe ausblenden.
    member_id: int | None


class CalendarOut(BaseModel):
    id: int
    name: str
    primary: bool
    selected: bool
    # None = gehört der ganzen Familie (nur relevant, wenn ausgewählt).
    member_id: int | None
    # Stundenplan des Kindes: nur auf der Seite „Stundenplan“, nicht im Kalender.
    timetable: bool
    # Bei iCloud/CalDAV: Termine dürfen geändert werden.
    writable: bool
    color_rules: list[ColorRule]
    synced_at: datetime | None
    # Fehlercode der letzten Synchronisation, z. B. `calendar.google_unreachable`.
    sync_error: str | None


class ConnectionOut(BaseModel):
    id: int
    provider: Literal["google", "ics", "caldav"]
    # Bei Google die E-Mail, beim Abo der Host des Links (der Link selbst bleibt geheim).
    account_email: str
    # Nur bei CalDAV: Adresse des Servers.
    server_url: str | None
    status: Literal["ok", "reconnect"]
    # False: Das Konto wurde verbunden, bevor FamQuest Termine ändern konnte; neu verbinden hilft.
    can_write: bool
    created_at: datetime
    calendars: list[CalendarOut]


class HolidaySettings(BaseModel):
    # Bundesland, z. B. "NW"; None = keins gewählt (dann weder Feiertage noch Ferien).
    region: Literal[REGIONS] | None = None  # type: ignore[valid-type]
    public: bool = False
    school: bool = False


class CalendarSettingsOut(BaseModel):
    # False, solange GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET oder TOKEN_ENCRYPTION_KEY fehlen.
    configured: bool
    # Muss in der Google Cloud Console als „Autorisierte Weiterleitungs-URI“ eingetragen sein.
    redirect_uri: str
    # False, solange TOKEN_ENCRYPTION_KEY fehlt; dann lassen sich keine Abos speichern.
    feeds_configured: bool
    family_color: str
    holidays: HolidaySettings
    connections: list[ConnectionOut]


class CalendarIn(BaseModel):
    selected: bool
    # None = ganze Familie.
    member_id: int | None = None
    # Fehlt das Feld, bleibt es, wie es ist; ein Stundenplan gehört immer einer Person.
    timetable: bool | None = None


class CalDavIn(BaseModel):
    # Leer: iCloud.
    url: Annotated[str, Field(max_length=2000)] = ""
    username: Annotated[str, Field(min_length=1, max_length=254)]
    password: Annotated[str, Field(min_length=1, max_length=500)]


class ColorRulesIn(BaseModel):
    rules: Annotated[list[ColorRule], Field(max_length=len(COLOR_IDS))]


class FamilyColorIn(BaseModel):
    color: FamilyColor


class CalendarStatusOut(BaseModel):
    # Mindestens ein Kalender ist ausgewählt oder Feiertage/Ferien sind eingeschaltet;
    # sonst zeigt das Display keinen Kalender an.
    enabled: bool
    # Kinder mit Stundenplan; für sie gibt es die Seite „Stundenplan“.
    timetable_member_ids: list[int]


class FeedIn(BaseModel):
    url: Annotated[str, Field(min_length=1, max_length=ics_feed.URL_MAX_LENGTH)]
    # Leer: Name aus der Datei (X-WR-CALNAME), sonst der Host.
    name: Annotated[str, Field(max_length=255)] = ""
    # None = ganze Familie.
    member_id: int | None = None
    # Stundenplan eines Kindes: erscheint nur auf dessen Seite „Stundenplan“.
    timetable: bool = False


class ConnectOut(BaseModel):
    url: str


def redirect_uri(request: Request) -> str:
    public_url = get_settings().public_url.strip().rstrip("/")
    if public_url:
        return f"{public_url}{request.app.url_path_for('google_callback')}"
    # Sonst aus der Anfrage; hinter einem Reverse Proxy nur richtig, wenn die App seinen
    # Proxy-Headern vertraut (FORWARDED_ALLOW_IPS).
    return str(request.url_for("google_callback"))


def settings_out(request: Request, db: DbSession) -> CalendarSettingsOut:
    connections = db.scalars(select(CalendarConnection).order_by(CalendarConnection.id)).all()
    # Hauptkalender zuerst, dann alphabetisch.
    calendars = db.scalars(
        select(Calendar).order_by(Calendar.primary.desc(), func.lower(Calendar.name), Calendar.id)
    ).all()
    family = get_family(db)
    rules = ColorRules(db)
    return CalendarSettingsOut(
        configured=get_settings().calendar_configured,
        redirect_uri=redirect_uri(request),
        feeds_configured=ics_feed.configured(),
        family_color=family.calendar_color,
        holidays=HolidaySettings(
            region=family.holiday_region,
            public=family.show_public_holidays,
            school=family.show_school_holidays,
        ),
        connections=[
            ConnectionOut(
                id=c.id,
                provider=c.provider,
                account_email=c.account_email,
                server_url=c.server_url if c.provider == caldav.PROVIDER else None,
                status=c.status,
                can_write=c.can_write,
                created_at=c.created_at,
                calendars=[
                    CalendarOut(
                        id=calendar.id,
                        name=calendar.name,
                        primary=calendar.primary,
                        selected=calendar.selected,
                        member_id=calendar.member_id,
                        timetable=calendar.timetable,
                        writable=calendar.access_role in ("owner", "writer"),
                        color_rules=[
                            ColorRule(color_id=color_id, member_id=member_id)
                            for color_id, member_id in sorted(
                                rules.of(calendar.id).items(), key=lambda rule: int(rule[0])
                            )
                        ],
                        synced_at=calendar.synced_at,
                        sync_error=calendar.sync_error,
                    )
                    for calendar in calendars
                    if calendar.connection_id == c.id
                ],
            )
            for c in connections
        ],
    )


@router.get("/settings")
def calendar_settings(
    request: Request, auth_session: ParentSession, db: DbSession
) -> CalendarSettingsOut:
    return settings_out(request, db)


@router.get("/status")
def calendar_status(_: CurrentSession, db: DbSession) -> CalendarStatusOut:
    family = get_family(db)
    holidays = family.holiday_region is not None and (
        family.show_public_holidays or family.show_school_holidays
    )
    shown = exists().where(Calendar.selected, ~Calendar.timetable)
    timetables = db.scalars(
        select(Calendar.member_id)
        .join(FamilyMember, FamilyMember.id == Calendar.member_id)
        .where(Calendar.selected, Calendar.timetable)
        .distinct()
        .order_by(Calendar.member_id)
    ).all()
    return CalendarStatusOut(
        enabled=holidays or bool(db.scalar(select(shown))),
        timetable_member_ids=list(timetables),
    )


@router.put("/calendars/{calendar_id}")
def update_calendar(
    calendar_id: int,
    body: CalendarIn,
    request: Request,
    background: BackgroundTasks,
    auth_session: ParentSession,
    db: DbSession,
) -> CalendarSettingsOut:
    """Kalender anzeigen oder nicht und einer Person oder der Familie zuordnen."""
    calendar = db.get(Calendar, calendar_id)
    if calendar is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "calendar.calendar_not_found")
    if body.member_id is not None and db.get(FamilyMember, body.member_id) is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "member.not_found")

    newly_selected = body.selected and not calendar.selected
    calendar.selected = body.selected
    calendar.member_id = body.member_id
    if body.timetable is not None:
        calendar.timetable = body.timetable
    if body.member_id is None:
        calendar.timetable = False
    if not body.selected:
        clear_events(db, calendar)
    db.commit()
    if newly_selected:
        # Termine gleich laden, nicht erst beim nächsten Durchlauf im Hintergrund.
        background.add_task(sync_all)
    return settings_out(request, db)


@router.put("/calendars/{calendar_id}/colors")
def set_color_rules(
    calendar_id: int,
    body: ColorRulesIn,
    request: Request,
    auth_session: ParentSession,
    db: DbSession,
) -> CalendarSettingsOut:
    """Terminfarben eines Kalenders Personen zuordnen oder ausblenden; ersetzt alle Regeln."""
    if db.get(Calendar, calendar_id) is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "calendar.calendar_not_found")
    rules = {rule.color_id: rule.member_id for rule in body.rules}
    for member_id in set(rules.values()) - {None}:
        if db.get(FamilyMember, member_id) is None:
            raise ApiError(status.HTTP_404_NOT_FOUND, "member.not_found")

    db.execute(delete(CalendarColorRule).where(CalendarColorRule.calendar_id == calendar_id))
    db.add_all(
        CalendarColorRule(calendar_id=calendar_id, color_id=color_id, member_id=member_id)
        for color_id, member_id in rules.items()
    )
    db.commit()
    return settings_out(request, db)


@router.put("/family-color")
def set_family_color(
    body: FamilyColorIn, request: Request, auth_session: ParentSession, db: DbSession
) -> CalendarSettingsOut:
    get_family(db).calendar_color = body.color
    db.commit()
    return settings_out(request, db)


@router.put("/holidays")
def set_holidays(
    body: HolidaySettings,
    request: Request,
    background: BackgroundTasks,
    auth_session: ParentSession,
    db: DbSession,
) -> CalendarSettingsOut:
    """Feiertage und Schulferien eines Bundeslands im Kalender zeigen."""
    family = get_family(db)
    family.holiday_region = body.region
    family.show_public_holidays = body.public
    family.show_school_holidays = body.school
    db.commit()
    if body.region and body.school:
        # Ferien gleich laden (passiert nur, wenn sie fehlen oder veraltet sind).
        background.add_task(sync_all)
    return settings_out(request, db)


@router.post("/sync")
def sync_now(request: Request, auth_session: ParentSession, db: DbSession) -> CalendarSettingsOut:
    """„Jetzt aktualisieren“; läuft gerade ein Durchlauf, gilt dessen Ergebnis."""
    if not get_settings().calendar_configured and not ics_feed.configured():
        raise ApiError(status.HTTP_409_CONFLICT, "calendar.not_configured")
    sync_all()
    db.expire_all()
    return settings_out(request, db)


@router.post("/feeds", dependencies=[NotInDemo])
def add_feed(
    body: FeedIn, request: Request, auth_session: ParentSession, db: DbSession
) -> CalendarSettingsOut:
    """Kalender per Link abonnieren; der Link wird gleich geprüft und die Termine geladen."""
    if not ics_feed.configured():
        raise ApiError(status.HTTP_409_CONFLICT, "calendar.feed_not_configured")
    if body.timetable and body.member_id is None:
        raise ApiError(status.HTTP_422_UNPROCESSABLE_CONTENT, "calendar.timetable_needs_member")
    if body.member_id is not None and db.get(FamilyMember, body.member_id) is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "member.not_found")
    try:
        url = ics_feed.normalize_url(body.url)
    except ics_feed.FeedError as exc:
        raise ApiError(status.HTTP_422_UNPROCESSABLE_CONTENT, exc.code) from exc
    account_id = ics_feed.account_id_for(url)
    duplicate = select(CalendarConnection).where(
        CalendarConnection.provider == ics_feed.PROVIDER,
        CalendarConnection.account_id == account_id,
    )
    if db.scalar(duplicate) is not None:
        raise ApiError(status.HTTP_409_CONFLICT, "calendar.feed_exists")

    family = get_family(db)
    tz = ZoneInfo(family.timezone)
    now = utcnow()
    window = window_for(now.astimezone(tz).date())
    try:
        feed = ics_feed.parse(ics_feed.fetch(url), window, tz)
    except ics_feed.FeedError as exc:
        raise ApiError(status.HTTP_422_UNPROCESSABLE_CONTENT, exc.code) from exc

    host = ics_feed.host_of(url)
    connection = CalendarConnection(
        provider=ics_feed.PROVIDER,
        account_id=account_id,
        account_email=host,
        feed_url=encrypt(url),
        created_by_user_id=auth_session.user_id,
    )
    db.add(connection)
    db.flush()
    calendar = Calendar(
        connection_id=connection.id,
        external_id=ics_feed.EXTERNAL_ID,
        name=body.name.strip() or feed.name or host,
        selected=True,
        member_id=body.member_id,
        timetable=body.timetable,
    )
    db.add(calendar)
    db.flush()
    store_feed(db, calendar, feed, window[0], now)
    logger.info("Kalender-Abo %s hinzugefügt (%s)", connection.id, host)
    return settings_out(request, db)


@router.post("/caldav", dependencies=[NotInDemo])
def connect_caldav(
    body: CalDavIn, request: Request, auth_session: ParentSession, db: DbSession
) -> CalendarSettingsOut:
    """iCloud (Apple-ID und app-spezifisches Passwort) oder ein anderer CalDAV-Server.

    Die Anmeldung wird sofort geprüft. Ist das Konto schon verbunden, gilt das neue Passwort
    (so wird eine abgelaufene Verbindung wieder gültig).
    """
    if not ics_feed.configured():
        raise ApiError(status.HTTP_409_CONFLICT, "calendar.feed_not_configured")
    try:
        url = caldav.normalize_url(body.url)
        account = caldav.Account(url, body.username.strip(), body.password.strip())
        caldav.discover(account)
    except caldav.CalDavError as exc:
        code = status.HTTP_422_UNPROCESSABLE_CONTENT
        raise ApiError(code, exc.code) from exc

    account_id = ics_feed.account_id_for(f"{url}|{account.username.lower()}")
    connection = db.scalar(
        select(CalendarConnection).where(
            CalendarConnection.provider == caldav.PROVIDER,
            CalendarConnection.account_id == account_id,
        )
    )
    if connection is None:
        connection = CalendarConnection(
            provider=caldav.PROVIDER,
            account_id=account_id,
            account_email=account.username,
            server_url=url,
            can_write=True,
            created_by_user_id=auth_session.user_id,
        )
        db.add(connection)
    connection.refresh_token = encrypt(account.password)
    connection.status = "ok"
    db.commit()
    try:
        refresh_caldav_calendars(db, connection, account)
    except caldav.CalDavError:
        db.rollback()
    logger.info("CalDAV verbunden (Verbindung %s, %s)", connection.id, ics_feed.host_of(url))
    return settings_out(request, db)


@router.post("/google/connect", dependencies=[NotInDemo])
def connect_google(request: Request, auth_session: ParentSession, db: DbSession) -> ConnectOut:
    """Startet die Anmeldung bei Google; das Frontend leitet zur gelieferten Adresse weiter."""
    if not get_settings().calendar_configured:
        raise ApiError(status.HTTP_409_CONFLICT, "calendar.not_configured")

    now = utcnow()
    db.execute(delete(OAuthState).where(OAuthState.expires_at <= now))
    state = new_token()
    verifier, challenge = google.new_pkce()
    uri = redirect_uri(request)
    db.add(
        OAuthState(
            state_hash=token_hash(state),
            session_id=auth_session.id,
            code_verifier=verifier,
            redirect_uri=uri,
            expires_at=now + STATE_LIFETIME,
        )
    )
    db.commit()
    # Hilft bei „redirect_uri_mismatch“: genau diese Adresse muss bei Google eingetragen sein.
    logger.info("Google-Anmeldung gestartet, Weiterleitungs-URI: %s", uri)
    return ConnectOut(url=google.authorization_url(state, challenge, uri))


def _back_to_parents(**params: str) -> RedirectResponse:
    return RedirectResponse(
        f"{PARENTS_PAGE}?{urlencode(params)}", status_code=status.HTTP_303_SEE_OTHER
    )


@router.get("/google/callback", name="google_callback")
def google_callback(
    request: Request,
    db: DbSession,
    state: str = "",
    code: str = "",
    error: str = "",
) -> RedirectResponse:
    """Rückkehr von Google (Browser-Weiterleitung, daher Antwort als Redirect statt JSON)."""
    now = utcnow()
    oauth_state = (
        db.scalars(select(OAuthState).where(OAuthState.state_hash == token_hash(state))).first()
        if state
        else None
    )
    # Der state gehört zu genau der Session, die die Anmeldung gestartet hat (Schutz vor CSRF).
    cookie = request.cookies.get(SESSION_COOKIE)
    auth_session = (
        db.scalars(select(AuthSession).where(AuthSession.token_hash == token_hash(cookie))).first()
        if cookie
        else None
    )
    if oauth_state is not None:
        db.delete(oauth_state)
        db.commit()
    if (
        oauth_state is None
        or auth_session is None
        or oauth_state.session_id != auth_session.id
        or oauth_state.expires_at <= now
        or auth_session.expires_at <= now
    ):
        logger.warning("Rückkehr von Google mit ungültigem oder abgelaufenem state")
        return _back_to_parents(calendar_error="calendar.state_invalid")

    if error or not code:
        # z. B. access_denied, wenn auf der Zustimmungsseite abgebrochen wurde.
        logger.info("Google-Anmeldung nicht abgeschlossen: %s", error or "kein Code")
        return _back_to_parents(calendar_error="calendar.access_denied")

    try:
        tokens = google.exchange_code(
            code, oauth_state.code_verifier, oauth_state.redirect_uri, now
        )
        claims = google.id_token_claims(tokens.id_token)
    except google.GoogleError as exc:
        return _back_to_parents(calendar_error=exc.code)

    connection = db.scalars(
        select(CalendarConnection).where(
            CalendarConnection.provider == "google",
            CalendarConnection.account_id == claims["sub"],
        )
    ).first()
    if connection is None:
        connection = CalendarConnection(
            provider="google",
            account_id=claims["sub"],
            created_by_user_id=auth_session.user_id,
        )
        db.add(connection)
    connection.account_email = claims["email"]
    connection.can_write = google.EVENTS_SCOPE in tokens.scope.split()
    google.store_tokens(connection, tokens)
    # Die Anmeldung bei Google hat etwas gedauert: Elternbereich wieder offen halten.
    unlock_parent_area(auth_session)
    db.commit()
    logger.info("Google-Kalender verbunden (Verbindung %s)", connection.id)
    try:
        # Die Kalender sollen gleich zur Auswahl stehen; sonst kommen sie mit der nächsten
        # Synchronisation.
        refresh_calendar_list(db, connection, tokens.access_token)
    except google.GoogleError:
        db.rollback()
    return _back_to_parents(calendar="connected")


@router.delete(
    "/connections/{connection_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[NotInDemo]
)
def disconnect(connection_id: int, auth_session: ParentSession, db: DbSession) -> None:
    connection = db.get(CalendarConnection, connection_id)
    if connection is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "calendar.connection_not_found")
    if connection.provider == "google":
        google.revoke(connection)
    db.delete(connection)
    db.commit()
