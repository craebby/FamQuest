"""Familien verwalten (Phase 17, MULTI_FAMILY): nur der Betreiber, im Elternbereich der ersten
Familie. Anlegen per Einladungslink, neuen Link erzeugen, sperren, entsperren und löschen."""

import datetime as dt

from fastapi import APIRouter, status
from pydantic import BaseModel

from app import central, families, tenancy
from app.auth import OperatorSession
from app.errors import ApiError
from app.logs import logger
from app.schemas import FamilyName

router = APIRouter(prefix="/families", tags=["families"])


class ManagedFamilyOut(BaseModel):
    id: int
    name: str
    first: bool
    suspended: bool
    created_at: dt.datetime
    accounts: int
    invite_expires_at: dt.datetime | None


class FamilyCreateIn(BaseModel):
    name: FamilyName


class InviteOut(BaseModel):
    family: ManagedFamilyOut
    # Pfad mit Einladung; die Adresse davor ergänzt das Frontend.
    invite_path: str


class SuspendIn(BaseModel):
    suspended: bool


class DeleteIn(BaseModel):
    # Zur Sicherheit muss der Name der Familie eingetippt werden.
    name: str


def _out(family_id: int) -> ManagedFamilyOut:
    item = next((f for f in central.overview() if f.id == family_id), None)
    if item is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "families.not_found")
    return ManagedFamilyOut(**vars(item), first=item.id == tenancy.FIRST)


def _invite_path(invite: str) -> str:
    return f"/setup?invite={invite}"


@router.get("")
def list_families(_: OperatorSession) -> list[ManagedFamilyOut]:
    return [
        ManagedFamilyOut(**vars(item), first=item.id == tenancy.FIRST)
        for item in central.overview()
    ]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_family(body: FamilyCreateIn, _: OperatorSession) -> InviteOut:
    info, invite = families.create_family(body.name.strip())
    logger.info("Familie %s im Elternbereich angelegt", info.id)
    return InviteOut(family=_out(info.id), invite_path=_invite_path(invite))


@router.post("/{family_id}/invite")
def renew_invite(family_id: int, _: OperatorSession) -> InviteOut:
    """Neuer Link, z. B. wenn der alte abgelaufen ist; der alte gilt danach nicht mehr."""
    try:
        invite = families.new_invite(family_id)
    except LookupError as error:
        raise ApiError(status.HTTP_404_NOT_FOUND, "families.not_found") from error
    except families.AlreadySetUp as error:
        raise ApiError(status.HTTP_409_CONFLICT, "families.already_set_up") from error
    return InviteOut(family=_out(family_id), invite_path=_invite_path(invite))


@router.put("/{family_id}/suspended")
def set_suspended(family_id: int, body: SuspendIn, _: OperatorSession) -> ManagedFamilyOut:
    if family_id == tenancy.FIRST:
        raise ApiError(status.HTTP_409_CONFLICT, "families.first_not_suspendable")
    try:
        families.set_suspended(family_id, body.suspended)
    except LookupError as error:
        raise ApiError(status.HTTP_404_NOT_FOUND, "families.not_found") from error
    logger.info("Familie %s %s", family_id, "gesperrt" if body.suspended else "entsperrt")
    return _out(family_id)


@router.delete("/{family_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_family(family_id: int, body: DeleteIn, _: OperatorSession) -> None:
    """Familie mit allen Daten endgültig löschen (z. B. eine Testfamilie)."""
    if family_id == tenancy.FIRST:
        raise ApiError(status.HTTP_409_CONFLICT, "families.first_not_deletable")
    info = central.family(family_id)
    if info is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "families.not_found")
    if body.name.strip().casefold() != info.name.strip().casefold():
        raise ApiError(status.HTTP_422_UNPROCESSABLE_CONTENT, "families.name_mismatch")
    try:
        families.delete_family(family_id)
    except LookupError as error:
        raise ApiError(status.HTTP_404_NOT_FOUND, "families.not_found") from error
