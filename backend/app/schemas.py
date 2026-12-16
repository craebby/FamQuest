import datetime as dt
import re
from functools import lru_cache
from typing import Annotated, Literal
from zoneinfo import available_timezones

from pydantic import AfterValidator, BaseModel, Field, StringConstraints
from pydantic_core import PydanticCustomError

PASSWORD_MIN_LENGTH = 10
# Rollen und Farben von Familienmitgliedern. Neue Werte lassen sich hier ergänzen;
# die Farbwerte selbst stehen im Frontend (frontend/src/memberColors.ts).
MEMBER_ROLES = ("parent", "child")
MEMBER_COLORS = ("orange", "blue", "purple", "green", "red", "teal", "yellow")
# Farbe der Familie im Kalender: die Personenfarben und zwei, die nur die Familie bekommt.
FAMILY_COLORS = (*MEMBER_COLORS, "pink", "slate")
# Tagesabschnitte in zeitlicher Reihenfolge; weitere Werte lassen sich ergänzen.
TIMES_OF_DAY = ("morning", "midday", "afternoon", "evening")
TASK_MAX_POINTS = 1000
MAX_INTERVAL_DAYS = 365
# Arten von Punktebuchungen.
POINT_KINDS = ("task_completed", "task_undone", "manual", "reward_redeemed", "companion_item")
# Begleiter-Tier und Belohnungen je Kind.
COMPANION_MODES = ("both", "companion", "rewards")
MANUAL_MAX_POINTS = 1000
REWARD_MAX_COST = 1000
# Status von Einlösungen; ein Freigabeprozess (requested, approved, rejected) kann folgen.
REDEMPTION_STATUSES = ("redeemed",)
# Mahlzeiten des Essensplans in zeitlicher Reihenfolge.
MEALS = ("breakfast", "lunch", "dinner", "snack")
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+$")


def _normalize_email(value: str) -> str:
    # Bewusst einfache Prüfung: Adressen wie "mama@familie.local" sollen im LAN erlaubt sein.
    value = value.strip().lower()
    if len(value) > 254 or not _EMAIL_PATTERN.match(value):
        raise PydanticCustomError("validation.invalid_email", "invalid email")
    return value


@lru_cache
def _timezones() -> frozenset[str]:
    return frozenset(available_timezones())


def _check_timezone(value: str) -> str:
    if value not in _timezones():
        raise PydanticCustomError("validation.invalid_timezone", "invalid timezone")
    return value


def _unique_sorted(values: list[int]) -> list[int]:
    return sorted(set(values))


def _not_zero(value: int) -> int:
    if value == 0:
        raise PydanticCustomError("validation.not_zero", "must not be zero")
    return value


def _one_of(values: tuple[str, ...]) -> AfterValidator:
    def check(value: str) -> str:
        if value not in values:
            raise PydanticCustomError("validation.invalid_choice", "invalid choice")
        return value

    return AfterValidator(check)


Email = Annotated[str, AfterValidator(_normalize_email)]
Password = Annotated[str, Field(min_length=PASSWORD_MIN_LENGTH, max_length=256)]
Pin = Annotated[str, Field(pattern=r"^\d{4,8}$")]
LanguageCode = Annotated[str, Field(pattern=r"^[a-z]{2}$")]
Timezone = Annotated[str, AfterValidator(_check_timezone)]
FamilyName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
MemberName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
MemberRole = Annotated[str, _one_of(MEMBER_ROLES)]
MemberColor = Annotated[str, _one_of(MEMBER_COLORS)]
FamilyColor = Annotated[str, _one_of(FAMILY_COLORS)]
TaskTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
TaskDescription = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]
# Iconify-Name "set:icon"; die Auswahl selbst kommt aus dem Icon-Katalog im Frontend.
IconName = Annotated[str, Field(max_length=100, pattern=r"^[a-z0-9-]+:[a-z0-9-]+$")]


def _collapse_spaces(value: str) -> str:
    # Mehrfache Leerzeichen wie beim Tippen am Touchscreen zusammenfassen.
    return re.sub(r"\s+", " ", value).strip()


# Eingetippter Name eines Gerichts oder Einkaufsartikels.
TypedName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
    AfterValidator(_collapse_spaces),
]
TimeOfDay = Annotated[str, _one_of(TIMES_OF_DAY)]
RewardName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
PointReason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Weekday = Annotated[int, Field(ge=1, le=7)]


class UserOut(BaseModel):
    email: str
    role: str
    language: str | None


class FamilyOut(BaseModel):
    name: str
    default_language: str
    timezone: str
    pin_enabled: bool


class MeResponse(BaseModel):
    user: UserOut
    family: FamilyOut
    csrf_token: str
    parent_unlocked: bool
    # Betreiber einer Installation mit mehreren Familien (Admin der ersten Familie).
    operator: bool = False


class MemberIn(BaseModel):
    name: MemberName
    role: MemberRole
    color: MemberColor
    # Termine mit Symbolen; weggelassen: beim Anlegen nur für Kinder, beim Ändern unverändert.
    event_symbols: bool | None = None


class MemberOrderIn(BaseModel):
    """Alle Personen in der gewünschten Reihenfolge."""

    member_ids: list[int]


class MemberOut(BaseModel):
    id: int
    name: str
    role: str
    color: str
    avatar_url: str | None
    event_symbols: bool
    companion_mode: str


class DailyRecurrence(BaseModel):
    kind: Literal["daily"]


class WeeklyRecurrence(BaseModel):
    kind: Literal["weekly"]
    # ISO-Wochentage: 1 = Montag … 7 = Sonntag
    weekdays: Annotated[list[Weekday], Field(min_length=1), AfterValidator(_unique_sorted)]


class OnceRecurrence(BaseModel):
    kind: Literal["once"]
    date: dt.date


class FlexibleRecurrence(BaseModel):
    """Ohne festen Tag: fällig ab `date`, danach `interval_days` nach der letzten Erledigung."""

    kind: Literal["flexible"]
    interval_days: Annotated[int, Field(ge=1, le=MAX_INTERVAL_DAYS)]
    date: dt.date


# Neue Arten (z. B. monatlich an einem Tag) kommen hier als weiteres Modell dazu.
Recurrence = Annotated[
    DailyRecurrence | WeeklyRecurrence | OnceRecurrence | FlexibleRecurrence,
    Field(discriminator="kind"),
]


class TaskIn(BaseModel):
    title: TaskTitle
    icon: IconName
    description: TaskDescription = ""
    points: Annotated[int, Field(ge=0, le=TASK_MAX_POINTS)]
    time_of_day: TimeOfDay | None = None
    color: MemberColor | None = None
    active: bool = True
    needs_approval: bool = False
    shared: bool = False
    extra: bool = False
    recurrence: Recurrence
    member_ids: Annotated[list[int], Field(min_length=1), AfterValidator(_unique_sorted)]


class MemberPositionOut(BaseModel):
    member_id: int
    position: int
    # Optionaler Routinenschritt: Punkte ja, Tagesfortschritt nein.
    optional: bool = False


class TaskOut(BaseModel):
    id: int
    title: str
    icon: str
    description: str
    points: int
    time_of_day: str | None
    color: str | None
    active: bool
    needs_approval: bool
    shared: bool
    extra: bool
    recurrence: Recurrence
    member_ids: list[int]
    # Platz in der Reihenfolge jeder Person.
    positions: list[MemberPositionOut]
    # Personen, für die die Aufgabe Schritt einer Routine ist.
    routine_member_ids: list[int] = []


class RoutineStepIn(BaseModel):
    task_id: int
    optional: bool = False


class RoutineStepOut(BaseModel):
    task_id: int
    optional: bool


class RoutineOut(BaseModel):
    id: int
    member_id: int
    time_of_day: str
    weekdays: list[int]
    # Schritte in ihrer Reihenfolge.
    steps: list[RoutineStepOut]


Weekdays = Annotated[list[Weekday], Field(max_length=7), AfterValidator(_unique_sorted)]


class RoutineCreateIn(BaseModel):
    member_id: int
    time_of_day: TimeOfDay
    # Diese Tage gehen der neuen Routine; andere Varianten desselben Tagesabschnitts geben sie ab.
    weekdays: Weekdays
    # Schritte einer bestehenden Routine übernehmen (z. B. „Wochenende anders“, Geschwisterkind).
    copy_from: int | None = None


class RoutineDaysIn(BaseModel):
    weekdays: Weekdays


class RoutineStepsIn(BaseModel):
    steps: Annotated[list[RoutineStepIn], Field(max_length=50)]


class RoutineStepAddIn(BaseModel):
    """Neuer Schritt am Ende: eine vorhandene Aufgabe (`task_id`) oder eine neue (`task`)."""

    task_id: int | None = None
    task: TaskIn | None = None
    optional: bool = False


class MemberDueOut(BaseModel):
    member_id: int
    # Vor heute: überfällig; nach heute: „demnächst“, kann aber schon erledigt werden.
    due_date: dt.date


class TodayTaskOut(BaseModel):
    id: int
    title: str
    icon: str
    points: int
    time_of_day: str | None
    color: str | None
    member_ids: list[int]
    needs_approval: bool
    # „Einer für alle“: erledigt für alle, sobald eine Person in done_member_ids steht.
    shared: bool
    extra: bool
    positions: list[MemberPositionOut]
    # Nur bei flexiblen Aufgaben: Fälligkeit je Person (bei „Einer für alle“ überall gleich).
    due_dates: list[MemberDueOut]
    # Personen, die die Aufgabe heute schon erledigt haben (auch ungeprüft).
    done_member_ids: list[int]
    # Davon: Erledigungen, die noch auf die Kontrolle der Eltern warten.
    pending_member_ids: list[int]


class MemberPointsOut(BaseModel):
    member_id: int
    # Heute mit Aufgaben verdiente Punkte (Tag in der Zeitzone der Familie).
    today: int
    total: int


class TodayOut(BaseModel):
    date: dt.date
    # Montag der laufenden Woche in der Zeitzone der Familie.
    week_start: dt.date
    time_of_day: str
    tasks: list[TodayTaskOut]
    points: list[MemberPointsOut]
    # Erledigungen aller Tage, die auf die Kontrolle der Eltern warten.
    pending_approvals: int


class PointBookingIn(BaseModel):
    """Manuelle Gutschrift (positiv) oder Abzug (negativ) durch die Eltern."""

    amount: Annotated[
        int,
        Field(ge=-MANUAL_MAX_POINTS, le=MANUAL_MAX_POINTS),
        AfterValidator(_not_zero),
    ]
    reason: PointReason


class PointTransactionOut(BaseModel):
    id: int
    amount: int
    kind: str
    reason: str | None
    # Icon der Aufgabe (solange sie noch existiert) bzw. der eingelösten Belohnung.
    icon: str | None
    task_date: dt.date | None
    created_at: dt.datetime


class PointHistoryOut(BaseModel):
    total: int
    transactions: list[PointTransactionOut]
    # Es gibt ältere Buchungen; abrufbar mit `before=<id der letzten Buchung>`.
    has_more: bool


class RewardIn(BaseModel):
    member_id: int
    name: RewardName
    icon: IconName
    description: TaskDescription = ""
    cost: Annotated[int, Field(ge=1, le=REWARD_MAX_COST)]
    active: bool = True


class RewardOut(BaseModel):
    id: int
    member_id: int
    name: str
    icon: str
    description: str
    cost: int
    active: bool


class RedemptionOut(BaseModel):
    id: int
    reward_id: int | None
    member_id: int
    status: str
    reward_name: str
    reward_icon: str
    cost: int
    created_at: dt.datetime


class RedemptionHistoryOut(BaseModel):
    redemptions: list[RedemptionOut]
    # Es gibt ältere Einlösungen; abrufbar mit `before=<id der letzten Einlösung>`.
    has_more: bool


class ApprovalOut(BaseModel):
    """Erledigung, die auf die Kontrolle der Eltern wartet."""

    id: int
    task_id: int
    title: str
    icon: str
    points: int
    member_id: int
    date: dt.date
    completed_at: dt.datetime


CompanionMode = Annotated[str, _one_of(COMPANION_MODES)]
CompanionName = Annotated[str, StringConstraints(strip_whitespace=True, max_length=24)]


class CompanionIn(BaseModel):
    """Tier aussuchen (einmal) oder den Namen ändern."""

    species: str
    name: CompanionName = ""


class CompanionModeIn(BaseModel):
    mode: CompanionMode


class CompanionWearIn(BaseModel):
    worn: bool


class CompanionItemOut(BaseModel):
    key: str
    slot: str
    cost: int


class CompanionOut(BaseModel):
    member_id: int
    mode: str
    # None = noch kein Tier ausgesucht.
    species: str | None
    name: str
    # "egg", "baby", "kid", "teen", "grown"
    stage: str
    # Tage mit mindestens einer Erledigung seit dem Aussuchen.
    care_days: int
    # Tage, ab denen die nächste Stufe bzw. das nächste Kunststück kommt (None = keins mehr).
    next_stage_at: int | None
    tricks: list[str]
    next_trick_at: int | None
    owned: list[str]
    equipped: dict[str, str]


class CompanionsOut(BaseModel):
    species: list[str]
    items: list[CompanionItemOut]
    companions: list[CompanionOut]
