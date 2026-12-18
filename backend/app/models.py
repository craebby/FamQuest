import datetime as dt
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    true,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Family(Base):
    """Die eine Familie dieser Installation (keine Mandantenlogik)."""

    __tablename__ = "families"
    # Erzwingt auf Datenbankebene, dass es höchstens eine Familie gibt.
    __table_args__ = (CheckConstraint("singleton", name="singleton"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    singleton: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=true(), unique=True
    )
    name: Mapped[str] = mapped_column(String(100))
    default_language: Mapped[str] = mapped_column(String(10))
    timezone: Mapped[str] = mapped_column(String(64), server_default="Europe/Berlin")
    parent_pin_hash: Mapped[str | None] = mapped_column(String(255))
    pin_enabled: Mapped[bool] = mapped_column(default=False, server_default="false")
    # Farbe der Familie im Kalender (Termine, die allen gehören); siehe schemas.FAMILY_COLORS.
    calendar_color: Mapped[str] = mapped_column(String(20), server_default="pink")
    # Bundesland für Feiertage und Schulferien im Kalender (z. B. "NW"); None = keins gewählt.
    holiday_region: Mapped[str | None] = mapped_column(String(10))
    show_public_holidays: Mapped[bool] = mapped_column(default=False, server_default="false")
    show_school_holidays: Mapped[bool] = mapped_column(default=False, server_default="false")
    # Ort für das Wetter auf der Startseite (aus der Ortssuche); None = kein Wetter.
    weather_place: Mapped[str | None] = mapped_column(String(200))
    weather_latitude: Mapped[float | None] = mapped_column(Float)
    weather_longitude: Mapped[float | None] = mapped_column(Float)
    # Einheit der Temperatur: "celsius" oder "fahrenheit" (Open-Meteo liefert Celsius).
    weather_unit: Mapped[str] = mapped_column(String(10), server_default="celsius")
    # Kacheln der Startseite in Reihenfolge, [{"id": "weather", "visible": true}, …];
    # None = Standardaufbau (siehe api/home.py).
    home_layout: Mapped[list[dict] | None] = mapped_column(JSONB)
    # Woche auf der Startseite: "rolling" (ab heute sieben Tage) oder "monday" (Montag bis Sonntag).
    home_week: Mapped[str] = mapped_column(String(10), server_default="rolling")
    # Bilderrahmen: Einblendungen und Anzeigedauer; None = Standard (siehe api/frame.py).
    frame_settings: Mapped[dict | None] = mapped_column(JSONB)
    # Essensplan: welche Mahlzeiten geplant werden; None = Standard (siehe api/meals.py).
    meal_settings: Mapped[dict | None] = mapped_column(JSONB)
    # Symbole für Termine, [{"icon": "…", "terms": ["Judo", …]}, …] (siehe app/event_symbols.py).
    event_symbols: Mapped[list[dict] | None] = mapped_column(JSONB)
    # Mealie: Modus, Adresse, verschlüsselter API-Token, Stand des Abgleichs (siehe app/mealie.py).
    mealie_settings: Mapped[dict | None] = mapped_column(JSONB)
    # Bon-Drucker: Adresse, an die „Drucken“ die Einkaufsliste schickt; None = kein Drucker.
    print_url: Mapped[str | None] = mapped_column(String(300))
    # Breite des Bons in Zeichen (32 passt auf 58-mm-Papier).
    print_width: Mapped[int] = mapped_column(SmallInteger, server_default="32")
    # Eigene Apps (Webseiten, z. B. Druckstation, Mealie, Server-Übersicht), am Display als eigene
    # Seite eingebettet: [{"name": "…", "url": "http://…", "icon": "printer"}, …].
    apps: Mapped[list[dict] | None] = mapped_column(JSONB)
    # Abendmodus: ab Sonnenuntergang wärmer und gedimmt (siehe app/evening.py).
    evening_mode: Mapped[bool] = mapped_column(default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class User(Base):
    """Login-Konto. E-Mail-Adressen werden kleingeschrieben gespeichert."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20))
    language: Mapped[str | None] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AuthSession(Base):
    """Serverseitige Session. Gespeichert wird nur der Hash des Cookie-Tokens."""

    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    csrf_token: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    parent_unlocked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship(lazy="joined")


class ApiToken(Base):
    """Schlüssel für andere Programme (Bon-Drucker, Home Assistant) unter `/api/v1`.

    Gespeichert wird nur der Hash; der Schlüssel selbst wird beim Anlegen einmal angezeigt.
    """

    __tablename__ = "api_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    # Die ersten Zeichen, damit man Schlüssel in der Liste auseinanderhält („fq_Ab3d…“).
    prefix: Mapped[str] = mapped_column(String(12))
    # "read" = nur lesen, "write" = auch eintragen und abhaken.
    scope: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class FamilyMember(Base):
    """Person im Haushalt, mit oder ohne eigenes Login-Konto."""

    __tablename__ = "family_members"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    # Erweiterbare Werte (siehe schemas.MEMBER_ROLES), bewusst kein Datenbank-Enum.
    role: Mapped[str] = mapped_column(String(20))
    # Jede Farbe gehört höchstens einer Person.
    color: Mapped[str] = mapped_column(String(20), unique=True)
    # Dateiname im Avatar-Verzeichnis; None = Initiale auf der Personenfarbe.
    avatar: Mapped[str | None] = mapped_column(String(64))
    # Reihenfolge in Familienansicht und Listen (aufsteigend), festgelegt im Elternbereich.
    position: Mapped[int] = mapped_column(server_default="0")
    # Termine der Person bekommen Symbole (siehe app/event_symbols.py); Standard nur für Kinder.
    event_symbols: Mapped[bool] = mapped_column(default=False, server_default="false")
    # Begleiter-Tier und Belohnungen (nur Kinder): "both", "companion" (nur das Tier) oder
    # "rewards" (nur Belohnungen, kein Tier); siehe schemas.COMPANION_MODES.
    companion_mode: Mapped[str] = mapped_column(String(20), server_default="both")
    # Optionale Verknüpfung mit einem Login-Konto (z. B. später für Kinder-Konten).
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), unique=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Task(Base):
    """Aufgabendefinition; wann sie ansteht, legt die zugehörige TaskRecurrence fest."""

    __tablename__ = "tasks"
    __table_args__ = (CheckConstraint("points >= 0", name="points_not_negative"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100))
    # Iconify-Name, z. B. "fluent-emoji-flat:toothbrush".
    icon: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(String(500))
    points: Mapped[int]
    # Erweiterbare Werte (siehe schemas.TIMES_OF_DAY); None = jederzeit.
    time_of_day: Mapped[str | None] = mapped_column(String(20))
    # None = Farbe der jeweiligen Person.
    color: Mapped[str | None] = mapped_column(String(20))
    active: Mapped[bool] = mapped_column(default=True, server_default="true")
    # Punkte erst, nachdem Eltern die Erledigung geprüft haben (z. B. „Zimmer aufgeräumt“).
    needs_approval: Mapped[bool] = mapped_column(default=False, server_default="false")
    # „Einer für alle“: Eine Erledigung durch eine zugeordnete Person gilt für alle.
    shared: Mapped[bool] = mapped_column(default=False, server_default="false")
    # Extra-Aufgabe: freiwillig, steht außerhalb der Routinen und zählt nicht zum Tagesfortschritt.
    extra: Mapped[bool] = mapped_column(default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    recurrence: Mapped["TaskRecurrence"] = relationship(cascade="all, delete-orphan", lazy="joined")
    assignments: Mapped[list["TaskAssignment"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="TaskAssignment.member_id"
    )


class TaskRecurrence(Base):
    """Wiederholungsregel einer Aufgabe (siehe app.recurrence)."""

    __tablename__ = "task_recurrences"
    __table_args__ = (
        CheckConstraint(
            "(kind <> 'weekly' OR cardinality(weekdays) > 0)"
            " AND (kind <> 'once' OR date IS NOT NULL)"
            " AND (kind <> 'flexible' OR (date IS NOT NULL AND interval_days > 0))",
            name="fields_for_kind",
        ),
    )

    task_id: Mapped[int] = mapped_column(
        ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True
    )
    # Erweiterbare Werte (siehe schemas.RECURRENCE_KINDS), bewusst kein Datenbank-Enum.
    kind: Mapped[str] = mapped_column(String(20))
    # ISO-Wochentage 1 (Montag) bis 7 (Sonntag), nur bei "weekly".
    weekdays: Mapped[list[int] | None] = mapped_column(ARRAY(SmallInteger))
    # Datum bei "once"; bei "flexible" die erste Fälligkeit.
    date: Mapped[dt.date | None] = mapped_column(Date)
    # Bei "flexible": fällig so viele Tage nach der letzten Erledigung.
    interval_days: Mapped[int | None] = mapped_column(SmallInteger)


class TaskAssignment(Base):
    """Zuordnung Aufgabe ↔ Person; jede Person erledigt und punktet getrennt."""

    __tablename__ = "task_assignments"
    __table_args__ = (UniqueConstraint("task_id", "member_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    # Der Unique-Constraint (task_id, member_id) dient zugleich als Index für task_id.
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"))
    member_id: Mapped[int] = mapped_column(
        ForeignKey("family_members.id", ondelete="CASCADE"), index=True
    )
    # Reihenfolge der Aufgaben dieser Person (Routinen in fester Abfolge); kleiner = früher.
    position: Mapped[int] = mapped_column(default=0, server_default="0")


class Routine(Base):
    """Routine eines Kindes: ein Tagesabschnitt an bestimmten Wochentagen, Schritte in Reihenfolge.

    Mehrere Routinen desselben Kindes und Tagesabschnitts sind Varianten (z. B. „Morgen Mo–Fr“ und
    „Morgen Sa–So“); ihre Wochentage überschneiden sich nie. Ist eine Aufgabe für eine Person
    Schritt einer Routine, steht sie für diese Person genau an den Tagen dieser Routine an; die
    eigene Wiederholung der Aufgabe gilt dann nur noch für andere Personen.
    """

    __tablename__ = "routines"

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int] = mapped_column(
        ForeignKey("family_members.id", ondelete="CASCADE"), index=True
    )
    # Einer von schemas.TIMES_OF_DAY; die Schritte haben denselben Tagesabschnitt.
    time_of_day: Mapped[str] = mapped_column(String(20))
    # ISO-Wochentage 1 (Montag) bis 7 (Sonntag); leer = an keinem Tag.
    weekdays: Mapped[list[int]] = mapped_column(ARRAY(SmallInteger), server_default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    steps: Mapped[list["RoutineStep"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="RoutineStep.position"
    )


class RoutineStep(Base):
    """Schritt einer Routine: eine Aufgabe an einem Platz, optional oder Pflicht."""

    __tablename__ = "routine_steps"
    __table_args__ = (UniqueConstraint("routine_id", "task_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    routine_id: Mapped[int] = mapped_column(ForeignKey("routines.id", ondelete="CASCADE"))
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(default=0, server_default="0")
    # Optional: steht in der Routine, bringt Punkte, zählt aber nicht zum Tagesfortschritt.
    optional: Mapped[bool] = mapped_column(default=False, server_default="false")


class TaskCompletion(Base):
    """Erledigung einer Aufgabe durch eine Person an einem Kalendertag der Familie.

    Rückgängig machen löscht die Zeile; der Unique-Constraint verhindert doppelte Erledigungen
    am selben Tag, auch bei gleichzeitigen Doppel-Tipps. Die Punkte stehen als Buchungen in
    PointTransaction. Bei Aufgaben mit Elternkontrolle ist `approved_at` leer, bis Eltern die
    Erledigung bestätigen; erst dann werden die Punkte gebucht.
    """

    __tablename__ = "task_completions"
    __table_args__ = (UniqueConstraint("task_id", "member_id", "date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"))
    member_id: Mapped[int] = mapped_column(
        ForeignKey("family_members.id", ondelete="CASCADE"), index=True
    )
    # Kalendertag in der Zeitzone der Familie, nicht in UTC.
    date: Mapped[dt.date] = mapped_column(Date, index=True)
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    # Gutgeschriebene Punkte; Rückgängig bucht genau diesen Betrag zurück, auch wenn sich
    # der Punktwert der Aufgabe inzwischen geändert hat.
    points: Mapped[int] = mapped_column(server_default="0")
    # None = wartet auf Kontrolle durch die Eltern.
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    approved_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )

    task: Mapped[Task] = relationship(lazy="joined")


class PointTransaction(Base):
    """Punktebuchung. Der Punktestand einer Person ist die Summe ihrer Buchungen.

    Buchungen werden nie geändert; Korrekturen sind Gegenbuchungen. Die Quelle hängt von der
    Art ab (siehe schemas.POINT_KINDS): Aufgabe und Tag bei Erledigungen, das buchende Konto
    bei manuellen Buchungen, die Einlösung bei Belohnungen.
    """

    __tablename__ = "point_transactions"
    __table_args__ = (
        CheckConstraint("amount <> 0", name="amount_not_zero"),
        CheckConstraint(
            "(kind NOT IN ('task_completed', 'task_undone') OR task_date IS NOT NULL)"
            " AND (kind <> 'manual' OR reason IS NOT NULL)"
            " AND (kind <> 'reward_redeemed' OR redemption_id IS NOT NULL)",
            name="source_for_kind",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int] = mapped_column(
        ForeignKey("family_members.id", ondelete="CASCADE"), index=True
    )
    amount: Mapped[int]
    # Erweiterbare Werte, bewusst kein Datenbank-Enum.
    kind: Mapped[str] = mapped_column(String(20))
    # Titel der Aufgabe zum Buchungszeitpunkt bzw. Begründung der Eltern.
    reason: Mapped[str | None] = mapped_column(String(200))
    # Bleibt erhalten, wenn die Aufgabe gelöscht wird.
    task_id: Mapped[int | None] = mapped_column(ForeignKey("tasks.id", ondelete="SET NULL"))
    # Tag der Erledigung in der Zeitzone der Familie.
    task_date: Mapped[dt.date | None] = mapped_column(Date)
    redemption_id: Mapped[int | None] = mapped_column(
        ForeignKey("reward_redemptions.id", ondelete="CASCADE")
    )
    created_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    task: Mapped[Task | None] = relationship(lazy="joined")
    redemption: Mapped["RewardRedemption | None"] = relationship(lazy="joined")


class Reward(Base):
    """Belohnung eines Kindes; Auswahl und Kosten sind je Kind festgelegt."""

    __tablename__ = "rewards"
    __table_args__ = (CheckConstraint("cost > 0", name="cost_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int] = mapped_column(
        ForeignKey("family_members.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(100))
    # Iconify-Name wie bei Aufgaben.
    icon: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(String(500))
    cost: Mapped[int]
    active: Mapped[bool] = mapped_column(default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RewardRedemption(Base):
    """Einlösung einer Belohnung. Name, Icon und Kosten werden kopiert, damit die Historie
    auch nach Änderung oder Löschen der Belohnung stimmt."""

    __tablename__ = "reward_redemptions"

    id: Mapped[int] = mapped_column(primary_key=True)
    reward_id: Mapped[int | None] = mapped_column(ForeignKey("rewards.id", ondelete="SET NULL"))
    member_id: Mapped[int] = mapped_column(
        ForeignKey("family_members.id", ondelete="CASCADE"), index=True
    )
    # Erweiterbare Werte (siehe schemas.REDEMPTION_STATUSES); in Phase 1 immer "redeemed".
    status: Mapped[str] = mapped_column(String(20))
    reward_name: Mapped[str] = mapped_column(String(100))
    reward_icon: Mapped[str] = mapped_column(String(100))
    cost: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CalendarConnection(Base):
    """Verbindung zu einem Kalenderkonto (Phase 2: Google).

    Die Tokens liegen verschlüsselt in der Datenbank (siehe app.crypto). Ein Konto kann nur einmal
    verbunden sein; erneutes Verbinden ersetzt die Tokens.
    """

    __tablename__ = "calendar_connections"
    __table_args__ = (UniqueConstraint("provider", "account_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    # Erweiterbare Werte, bewusst kein Datenbank-Enum: "google" oder "ics" (Abo per Link).
    provider: Mapped[str] = mapped_column(String(20))
    # Stabile Konto-Id des Anbieters (bei Google `sub`, beim Abo ein Hash des Links) und zur
    # Anzeige die E-Mail (beim Abo der Host).
    account_id: Mapped[str] = mapped_column(String(255))
    account_email: Mapped[str] = mapped_column(String(254))
    # Google: Refresh-Token, CalDAV: Passwort (beides verschlüsselt); ein Abo hat stattdessen den
    # verschlüsselten Link.
    refresh_token: Mapped[str | None] = mapped_column(Text)
    feed_url: Mapped[str | None] = mapped_column(Text)
    # Adresse des CalDAV-Servers (z. B. https://caldav.icloud.com/).
    server_url: Mapped[str | None] = mapped_column(Text)
    access_token: Mapped[str | None] = mapped_column(Text)
    access_token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # "ok" oder "reconnect" (Zugriff widerrufen, Token ungültig); siehe app.google.
    status: Mapped[str] = mapped_column(String(20), server_default="ok")
    # Schreibzugriff erlaubt; ältere Verbindungen lesen nur, bis sie neu verbunden sind.
    can_write: Mapped[bool] = mapped_column(default=False, server_default="false")
    created_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Calendar(Base):
    """Kalender eines verbundenen Kontos.

    Ausgewählte Kalender werden synchronisiert und angezeigt. Sie gehören einer Person
    (`member_id`) oder, ohne Person, der ganzen Familie.
    """

    __tablename__ = "calendars"
    __table_args__ = (UniqueConstraint("connection_id", "external_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    connection_id: Mapped[int] = mapped_column(
        ForeignKey("calendar_connections.id", ondelete="CASCADE")
    )
    # Kalender-Id beim Anbieter, bei Google z. B. die E-Mail-Adresse oder "…@group.calendar…".
    external_id: Mapped[str] = mapped_column(String(1024))
    name: Mapped[str] = mapped_column(String(255))
    # Hauptkalender des Kontos.
    primary: Mapped[bool] = mapped_column(default=False, server_default="false")
    selected: Mapped[bool] = mapped_column(default=False, server_default="false")
    # Rolle des Kontos beim Anbieter, z. B. "owner", "writer" oder "reader".
    access_role: Mapped[str | None] = mapped_column(String(20))
    member_id: Mapped[int | None] = mapped_column(
        ForeignKey("family_members.id", ondelete="SET NULL"), index=True
    )
    # Stundenplan eines Kindes: erscheint nur auf der Seite „Stundenplan“, nicht im Kalender.
    timetable: Mapped[bool] = mapped_column(default=False, server_default="false")
    # Stand der inkrementellen Synchronisation (siehe app.calendar_sync).
    sync_token: Mapped[str | None] = mapped_column(Text)
    # Zeitraum der gespeicherten Termine und wann er zuletzt vollständig geladen wurde.
    window_start: Mapped[dt.date | None] = mapped_column(Date)
    window_loaded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Letzte erfolgreiche Synchronisation und ggf. der Fehlercode der letzten fehlgeschlagenen.
    synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sync_error: Mapped[str | None] = mapped_column(String(64))

    connection: Mapped[CalendarConnection] = relationship(lazy="joined")


class CalendarColorRule(Base):
    """Eine Terminfarbe eines Kalenders gehört einer Person (siehe app.calendar_colors)."""

    __tablename__ = "calendar_color_rules"

    calendar_id: Mapped[int] = mapped_column(
        ForeignKey("calendars.id", ondelete="CASCADE"), primary_key=True
    )
    color_id: Mapped[str] = mapped_column(String(8), primary_key=True)
    # Ohne Person: Termine dieser Farbe werden ausgeblendet. Geht die Person, geht auch die Regel.
    member_id: Mapped[int | None] = mapped_column(
        ForeignKey("family_members.id", ondelete="CASCADE")
    )


class CalendarEvent(Base):
    """Termin eines ausgewählten Kalenders im geladenen Zeitraum.

    Serientermine liegen als einzelne Vorkommen vor. Ganztägige Termine haben `start_date`
    und `end_date` (exklusiv), alle anderen `start_at` und `end_at`.
    """

    __tablename__ = "calendar_events"
    __table_args__ = (
        UniqueConstraint("calendar_id", "external_id"),
        CheckConstraint(
            "(all_day AND start_date IS NOT NULL AND end_date IS NOT NULL)"
            " OR (NOT all_day AND start_at IS NOT NULL AND end_at IS NOT NULL)",
            name="times_for_kind",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    calendar_id: Mapped[int] = mapped_column(ForeignKey("calendars.id", ondelete="CASCADE"))
    external_id: Mapped[str] = mapped_column(String(1024))
    # Gleicher Termin in mehreren Kalendern (z. B. Einladung an beide Eltern) → eine Anzeige.
    ical_uid: Mapped[str | None] = mapped_column(String(1024))
    # Vorkommen eines Serientermins.
    recurring: Mapped[bool] = mapped_column(default=False, server_default="false")
    # Ohne Titel (z. B. nur „beschäftigt“ freigegeben) zeigt das Frontend einen Platzhalter.
    title: Mapped[str | None] = mapped_column(String(500))
    location: Mapped[str | None] = mapped_column(String(500))
    # Als reiner Text (HTML aus Google wird beim Abruf entfernt).
    description: Mapped[str | None] = mapped_column(Text)
    # Terminfarbe bei Google ("1" bis "11"); ohne eigene Farbe None.
    color_id: Mapped[str | None] = mapped_column(String(8))
    all_day: Mapped[bool]
    start_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    start_date: Mapped[dt.date | None] = mapped_column(Date)
    end_date: Mapped[dt.date | None] = mapped_column(Date)


class SchoolHoliday(Base):
    """Schulferien eines Bundeslands, geladen von OpenHolidays (siehe app.school_holidays)."""

    __tablename__ = "school_holidays"

    id: Mapped[int] = mapped_column(primary_key=True)
    region: Mapped[str] = mapped_column(String(10), index=True)
    start_date: Mapped[dt.date] = mapped_column(Date)
    # Exklusiv wie bei ganztägigen Terminen.
    end_date: Mapped[dt.date] = mapped_column(Date)
    name_de: Mapped[str] = mapped_column(String(200))
    name_en: Mapped[str] = mapped_column(String(200))
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class OAuthState(Base):
    """Offene OAuth-Anmeldung: gehört zu einer Session und gilt nur wenige Minuten."""

    __tablename__ = "oauth_states"

    id: Mapped[int] = mapped_column(primary_key=True)
    state_hash: Mapped[str] = mapped_column(String(64), unique=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("sessions.id", ondelete="CASCADE"), index=True
    )
    # PKCE-Verifier und die Rückleitungs-Adresse, die beim Token-Tausch gleich sein muss.
    code_verifier: Mapped[str] = mapped_column(String(128))
    redirect_uri: Mapped[str] = mapped_column(String(500))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Photo(Base):
    """Foto für den Bilderrahmen; die Dateien liegen im Upload-Verzeichnis (siehe photos.py)."""

    __tablename__ = "photos"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Zufälliger Schlüssel der Dateien `<key>.webp` (Anzeige) und `<key>-thumb.webp` (Vorschau).
    file_key: Mapped[str] = mapped_column(String(32), unique=True)
    width: Mapped[int]
    height: Mapped[int]
    # Aufnahmezeit laut Kamera (Ortszeit ohne Zeitzone, wie in den EXIF-Daten); None = unbekannt.
    taken_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False))
    # Ausgeblendete Fotos bleiben erhalten, erscheinen aber nicht im Bilderrahmen.
    visible: Mapped[bool] = mapped_column(default=True, server_default=true())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Dish(Base):
    """Gericht für den Essensplan. Entsteht beim Eintippen im Plan und wird danach vorgeschlagen.

    Mit Zutaten oder Schritten ist es ein Rezept (Rezeptsammlung unter „Essen“).
    """

    __tablename__ = "dishes"
    __table_args__ = (
        CheckConstraint("rating BETWEEN 1 AND 5", name="rating_range"),
        CheckConstraint("servings BETWEEN 1 AND 50", name="servings_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    # Iconify-Name wie bei Aufgaben.
    icon: Mapped[str] = mapped_column(String(100))
    # Eigenes Foto `<key>.webp` im Upload-Ordner „dishes“; ersetzt das Symbol in der Anzeige.
    image: Mapped[str | None] = mapped_column(String(64))
    # Rezept: Zutaten („ca. 600 g Pellkartoffeln“) und Schritte, je ein Text, in Reihenfolge.
    ingredients: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]")
    steps: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]")
    # Für wie viele Portionen die Mengen der Zutaten gelten; ohne Angabe None.
    servings: Mapped[int | None] = mapped_column(SmallInteger)
    # Wie es der Familie schmeckt, 1 bis 5 Sterne; steuert „Woche füllen“.
    rating: Mapped[int | None] = mapped_column(SmallInteger)
    # Mit Mealie verknüpft: Solange Mealie eingeschaltet ist, gilt dessen Rezept. `mealie_auto`:
    # vom Abgleich für ein Mealie-Rezept angelegt (statt von Hand verknüpft).
    mealie_id: Mapped[str | None] = mapped_column(
        ForeignKey("mealie_recipes.id", ondelete="SET NULL"), index=True
    )
    mealie_auto: Mapped[bool] = mapped_column(default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    mealie_recipe: Mapped["MealieRecipe | None"] = relationship(lazy="joined")


class MealieRecipe(Base):
    """Rezept aus Mealie, wie es der letzte Abgleich gesehen hat. So geht der Essensplan auch,
    wenn Mealie gerade nicht erreichbar ist."""

    __tablename__ = "mealie_recipes"

    # ID des Rezepts in Mealie (UUID).
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    slug: Mapped[str] = mapped_column(String(300))
    name: Mapped[str] = mapped_column(String(300))
    # Kennung des Bilds in Mealie; None = kein Bild. Ändert sich mit dem Bild.
    image: Mapped[str | None] = mapped_column(String(64))
    # Bewertung in Mealie, 1 bis 5 Sterne; None = keine.
    rating: Mapped[int | None] = mapped_column(SmallInteger)
    servings: Mapped[int | None] = mapped_column(SmallInteger)
    ingredients: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]")
    steps: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]")
    # Stand in Mealie (`updatedAt`); nur bei einer Änderung wird das Rezept neu geholt.
    updated: Mapped[str | None] = mapped_column(String(64))


# Gleicher Name in anderer Schreibweise ist dasselbe Gericht („nudeln“ = „Nudeln“).
Index("uq_dishes_name_lower", func.lower(Dish.name), unique=True)


class MealPlanEntry(Base):
    """Ein Gericht im Essensplan: an einem Tag zu einer Mahlzeit (siehe schemas.MEALS).

    Eine Variante gilt nur für diesen Eintrag: eine Notiz („mit Linsen statt Hack“) und/oder eine
    eigene Fassung des Rezepts; das Rezept des Gerichts bleibt, wie es ist.
    """

    __tablename__ = "meal_plan_entries"
    # Der Unique-Constraint (date, meal) dient zugleich als Index für date.
    __table_args__ = (
        UniqueConstraint("date", "meal"),
        CheckConstraint("variant_servings BETWEEN 1 AND 50", name="variant_servings_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[dt.date] = mapped_column(Date)
    meal: Mapped[str] = mapped_column(String(20))
    dish_id: Mapped[int] = mapped_column(ForeignKey("dishes.id"), index=True)
    note: Mapped[str | None] = mapped_column(String(100))
    # Eigene Fassung des Rezepts für diesen Tag; ohne Variante beide None.
    variant_ingredients: Mapped[list[str] | None] = mapped_column(JSONB)
    variant_steps: Mapped[list[str] | None] = mapped_column(JSONB)
    variant_servings: Mapped[int | None] = mapped_column(SmallInteger)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    dish: Mapped[Dish] = relationship(lazy="joined")


class ShoppingItem(Base):
    """Artikel für die Einkaufsliste. Entsteht beim Eintippen, bleibt danach als Vorschlag erhalten
    und steht entweder auf der Liste (`on_list`) oder nicht."""

    __tablename__ = "shopping_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    # Iconify-Name wie bei Aufgaben.
    icon: Mapped[str] = mapped_column(String(100))
    on_list: Mapped[bool] = mapped_column(default=False, server_default="false")
    # Menge oder Hinweis („2 ×“, „laktosefrei“); gilt nur, solange der Artikel auf der Liste steht.
    note: Mapped[str | None] = mapped_column(String(60))
    # Aus welchen Rezepten der Artikel auf die Liste kam („Chili, Lasagne“); gilt wie `note` nur,
    # solange er auf der Liste steht.
    recipes: Mapped[str | None] = mapped_column(String(200))
    # Wann auf die Liste gesetzt (Reihenfolge) und wann abgehakt. Abgehakte bleiben bis zum Ende
    # des Tages (Zeitzone der Familie) sichtbar, danach gelten sie als nicht mehr auf der Liste.
    added_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Laden bzw. Bereich im Supermarkt, wenn von Hand verschoben (z. B. „chilled“, „drugstore“);
    # None = automatisch nach Name und Symbol (Regeln im Frontend).
    area: Mapped[str | None] = mapped_column(String(20))
    # Platz innerhalb des Bereichs, wenn von Hand sortiert; None = nach der Zeit des Eintragens.
    # Bleibt beim Abhaken erhalten, so kommt der Artikel beim nächsten Mal an dieselbe Stelle.
    position: Mapped[int | None] = mapped_column()
    # Wie oft auf die Liste gesetzt; häufige kommen in den Vorschlägen zuerst.
    times_added: Mapped[int] = mapped_column(default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# Gleicher Name in anderer Schreibweise ist derselbe Artikel („milch“ = „Milch“).
Index("uq_shopping_items_name_lower", func.lower(ShoppingItem.name), unique=True)


class ChoreRoom(Base):
    """Raum oder Bereich im Putzplan, frei benannt (z. B. „Bad oben“, „Garten“)."""

    __tablename__ = "chore_rooms"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60))
    # Iconify-Name wie bei Aufgaben.
    icon: Mapped[str] = mapped_column(String(100))
    # Reihenfolge in Ansicht und Verwaltung (aufsteigend).
    position: Mapped[int] = mapped_column(default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# Gleicher Name in anderer Schreibweise ist derselbe Raum („bad“ = „Bad“).
Index("uq_chore_rooms_name_lower", func.lower(ChoreRoom.name), unique=True)


class Chore(Base):
    """Wiederkehrende Hausarbeit im Putzplan. Sie gehört dem Haushalt, nicht einer Person, und hat
    keinen festen Termin: Wie dringend sie ist, ergibt sich aus dem Abstand und der letzten
    Erledigung (siehe app.chores)."""

    __tablename__ = "chores"
    __table_args__ = (CheckConstraint("interval_days > 0", name="interval_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    room_id: Mapped[int] = mapped_column(
        ForeignKey("chore_rooms.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(100))
    # Iconify-Name wie bei Aufgaben.
    icon: Mapped[str] = mapped_column(String(100))
    # So viele Tage nach der letzten Erledigung ist sie wieder fällig.
    interval_days: Mapped[int] = mapped_column(SmallInteger)
    # Gilt als letzte Erledigung, solange es keine echte gibt (Stand beim Anlegen).
    anchor_date: Mapped[dt.date] = mapped_column(Date)
    # Pausierte Aufgaben bleiben gespeichert, erscheinen aber nicht im Putzplan.
    active: Mapped[bool] = mapped_column(default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ChoreCompletion(Base):
    """Erledigung einer Hausarbeit an einem Kalendertag der Familie; wer es war, ist freiwillig.

    Rückgängig machen löscht die Zeile. Höchstens eine Erledigung je Tag, auch bei Doppel-Tipps.
    """

    __tablename__ = "chore_completions"
    # Der Unique-Constraint (chore_id, date) dient zugleich als Index für chore_id.
    __table_args__ = (UniqueConstraint("chore_id", "date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    chore_id: Mapped[int] = mapped_column(ForeignKey("chores.id", ondelete="CASCADE"))
    # Bleibt als Erledigung erhalten, wenn die Person gelöscht wird.
    member_id: Mapped[int | None] = mapped_column(
        ForeignKey("family_members.id", ondelete="SET NULL"), index=True
    )
    # Kalendertag in der Zeitzone der Familie, nicht in UTC.
    date: Mapped[dt.date] = mapped_column(Date)
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Todo(Base):
    """Einmaliges für den Haushalt ohne Person und Termin („Hühnerfutter holen“). Wer es macht,
    hakt ab; Abgehaktes bleibt bis zum Ende des Tages sichtbar und zählt danach nur noch für die
    faire Verteilung."""

    __tablename__ = "todos"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100))
    # Iconify-Name wie bei Aufgaben.
    icon: Mapped[str] = mapped_column(String(100))
    # Kalendertag der Erledigung in der Zeitzone der Familie; None = noch offen.
    done_date: Mapped[dt.date | None] = mapped_column(Date, index=True)
    # Wer es war, falls angegeben; bleibt als Erledigung erhalten, wenn die Person gelöscht wird.
    done_by: Mapped[int | None] = mapped_column(
        ForeignKey("family_members.id", ondelete="SET NULL"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Companion(Base):
    """Begleiter-Tier eines Kindes. Es wächst mit den Tagen, an denen das Kind etwas erledigt
    hat (gezählt ab `started_on`); es wird nie bestraft, siehe app/companions.py."""

    __tablename__ = "companions"

    member_id: Mapped[int] = mapped_column(
        ForeignKey("family_members.id", ondelete="CASCADE"), primary_key=True
    )
    # Tierart, siehe companions.SPECIES.
    species: Mapped[str] = mapped_column(String(30))
    name: Mapped[str | None] = mapped_column(String(24))
    # Tag des Schlüpfens-Beginns in der Zeitzone der Familie.
    started_on: Mapped[dt.date] = mapped_column(Date)
    # Getragenes Zubehör je Platz, {"head": "crown", "toy": "balloon"}.
    equipped: Mapped[dict] = mapped_column(JSONB, server_default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CompanionItem(Base):
    """Mit Punkten gekauftes Zubehör; bleibt beim Kind, auch wenn das Tier neu gewählt wird."""

    __tablename__ = "companion_items"
    __table_args__ = (UniqueConstraint("member_id", "item"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int] = mapped_column(
        ForeignKey("family_members.id", ondelete="CASCADE"), index=True
    )
    # Schlüssel aus companions.ITEMS.
    item: Mapped[str] = mapped_column(String(30))
    cost: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
