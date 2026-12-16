"""Verwaltung auf der Kommandozeile, z. B. im Container:

    docker compose exec app python -m app.cli users
    docker compose exec -it app python -m app.cli reset-password mama@example.org

Mit MULTI_FAMILY außerdem (siehe README, „Mehrere Familien“):

    docker compose exec app python -m app.cli families
    docker compose exec app python -m app.cli add-family "Familie Muster"
    docker compose exec app python -m app.cli suspend 2      (unsuspend 2 hebt es auf)

Für den Fall, dass niemand mehr ins Konto kommt (es gibt bewusst keinen Versand von E-Mails).
"""

import argparse
import getpass
import sys

from sqlalchemy import select

from app import central, families, tenancy
from app.config import get_settings
from app.db import SessionLocal
from app.logs import configure_logging
from app.models import User
from app.schemas import PASSWORD_MIN_LENGTH
from app.security import hash_secret


def list_users() -> int:
    with SessionLocal() as db:
        users = list(db.scalars(select(User).order_by(User.id)))
    if not users:
        print("Noch kein Konto angelegt (Einrichtung im Browser öffnen).")
    for user in users:
        print(f"{user.email}  ({user.role})")
    return 0


def read_password(from_stdin: bool) -> str | None:
    if from_stdin:
        return sys.stdin.readline().rstrip("\n")
    first = getpass.getpass("Neues Passwort: ")
    if getpass.getpass("Passwort wiederholen: ") != first:
        print("Die Passwörter stimmen nicht überein.", file=sys.stderr)
        return None
    return first


def reset_password(email: str, from_stdin: bool) -> int:
    email = email.strip().lower()
    with SessionLocal() as db:
        user = db.scalars(select(User).where(User.email == email)).one_or_none()
        if user is None:
            print(f"Kein Konto mit der E-Mail-Adresse {email}. Vorhandene Konten:", file=sys.stderr)
            for other in db.scalars(select(User.email).order_by(User.id)):
                print(f"  {other}", file=sys.stderr)
            return 1
        password = read_password(from_stdin)
        if password is None:
            return 1
        if len(password) < PASSWORD_MIN_LENGTH:
            print(
                f"Das Passwort braucht mindestens {PASSWORD_MIN_LENGTH} Zeichen.", file=sys.stderr
            )
            return 1
        user.password_hash = hash_secret(password)
        db.commit()
    print(f"Das Passwort für {email} ist geändert. Die Anmeldung geht jetzt damit.")
    return 0


def _family_ids() -> list[int]:
    if not get_settings().multi_family:
        return [tenancy.FIRST]
    return [family.id for family in central.families()]


def list_families() -> int:
    if not get_settings().multi_family:
        print("MULTI_FAMILY ist aus: es gibt genau eine Familie.")
        return 0
    for family in central.families():
        state = "gesperrt" if family.suspended else "aktiv"
        print(f"{family.id:>3}  {family.name}  ({family.db_name}, {state})")
    return 0


def add_family(name: str) -> int:
    if not get_settings().multi_family:
        print("Dafür muss MULTI_FAMILY=true gesetzt sein.", file=sys.stderr)
        return 1
    family, invite = families.create_family(name.strip())
    print(f"Familie {family.id} angelegt: {family.name}")
    print("Einladungslink zum Einrichten (7 Tage gültig, nur einmal nutzbar):")
    print(f"  {families.invite_url(invite)}")
    if not get_settings().public_url:
        print("(PUBLIC_URL ist nicht gesetzt: die eigene Adresse vor /setup ergänzen.)")
    return 0


def suspend(family_id: int, suspended: bool) -> int:
    try:
        families.set_suspended(family_id, suspended)
    except (ValueError, LookupError) as error:
        print(f"Geht nicht: {error}", file=sys.stderr)
        return 1
    print(f"Familie {family_id} ist {'gesperrt' if suspended else 'wieder aktiv'}.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description="FamQuest-Verwaltung")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("users", help="Konten auflisten")
    reset = commands.add_parser("reset-password", help="Passwort eines Kontos neu setzen")
    reset.add_argument("email")
    reset.add_argument(
        "--password-stdin",
        action="store_true",
        help="Passwort aus der Standardeingabe lesen statt nachzufragen",
    )
    commands.add_parser("migrate", help="Datenbank-Migrationen (alle Familien)")
    commands.add_parser("families", help="Familien auflisten (MULTI_FAMILY)")
    add = commands.add_parser("add-family", help="Familie mit Einladungslink anlegen")
    add.add_argument("name")
    for name, text in (("suspend", "Familie sperren"), ("unsuspend", "Sperre aufheben")):
        commands.add_parser(name, help=text).add_argument("family_id", type=int)
    args = parser.parse_args(argv)
    if args.command == "migrate":
        configure_logging(get_settings().log_level)
        families.migrate_all()
        return 0
    if args.command == "families":
        return list_families()
    if args.command == "add-family":
        return add_family(args.name)
    if args.command in ("suspend", "unsuspend"):
        return suspend(args.family_id, args.command == "suspend")
    if args.command == "users":
        return max(_in_family(family_id, list_users) for family_id in _family_ids())
    family_id = tenancy.FIRST
    if get_settings().multi_family:
        family_id = central.family_for_email(args.email) or tenancy.FIRST
    return _in_family(family_id, lambda: reset_password(args.email, args.password_stdin))


def _in_family(family_id: int, run) -> int:
    with tenancy.family_scope(family_id):
        if get_settings().multi_family:
            print(f"Familie {family_id}:")
        return run()


if __name__ == "__main__":
    sys.exit(main())
