"""The People screen (AJ3, #411): the admin adds people and looks after their accounts.

Every route is the admin's. The screen lists everyone with their access, state and last
sign-in; adds a person as a member or with full access, with a one-time setup link; changes
member ↔ full access; switches "keeps the shelves" for full access; pauses and resumes; resets
a PIN (which signs the person out everywhere and issues a link); and sets a member's assistant
limits within the house maximum. **It never creates, changes or pauses an admin, and never
acts on the signed-in admin.** Every change is audited, in the same transaction as the change.

AS6 (PV59-03): **"Remove and erase"**, for a paused person. A dry run counts, per table, what
would be deleted, moved to the admin, renamed or kept without them (``services/erase.py``); the
erase itself runs at those exact counts, in one transaction, with one audit row that keeps the
counts and their access, never their name. Each real use is at the owner's word (#452).
"""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import AdminUser
from src.clock import utcnow
from src.database import get_db
from src.models.ai import AiSettings
from src.models.profile import Profile, UserRole
from src.schemas.people_admin import (
    AddPersonRequest,
    AssistantLimits,
    AssistantLimitsRequest,
    ChangePersonRequest,
    ErasedResponse,
    EraseLine,
    ErasePlanResponse,
    EraseRequest,
    PeopleResponse,
    PersonAccess,
    PersonRow,
    SetupLinkIssuedResponse,
)
from src.services.ai.caps import (
    MAX_COST_CAP_USD,
    MAX_MESSAGE_CAP,
    effective_cost_cap,
    get_or_create_settings,
)
from src.services.audit import record_action
from src.services.erase import NAME_MISMATCH, ErasePlan, EraseRefused, erase, plan_erase
from src.services.setup_links import (
    IssuedLink,
    display_name_key,
    has_hidden_characters,
    issue_link,
    live_link_expiries,
    person_state,
    revoke_live_links,
    sign_out_everywhere,
    tidy_display_name,
)

router = APIRouter(prefix="/api/v1", tags=["people"])

Database = Annotated[AsyncSession, Depends(get_db)]

NEVER_AN_ADMIN = "The People screen never changes an admin."
NAME_TAKEN = "Someone is already called that."
HIDDEN_CHARACTERS = "A name can't hold invisible or control characters."
MEMBERS_KEEP_NO_SHELVES = "Only someone with full access can keep the shelves."
ONLY_MEMBERS_LIMITS = "Only a member's assistant limits are set here; others set their own."
RESUME_FIRST = "Resume them first."

_ACCESS_ROLES = {"full": UserRole.viewer, "member": UserRole.member}


def _access(person: Profile) -> PersonAccess:
    if person.role == UserRole.admin:
        return "admin"
    return "full" if person.role == UserRole.viewer else "member"


def _limits(settings: AiSettings) -> AssistantLimits:
    """The limits as they apply, as the assistant's own settings read them."""
    return AssistantLimits(
        dailyMessageCap=min(settings.daily_message_cap, MAX_MESSAGE_CAP),
        dailyCostCapUsd=f"{effective_cost_cap(Decimal(settings.daily_cost_cap_usd)):.2f}",
    )


async def _rows(db: AsyncSession, people: list[Profile], admin: Profile) -> list[PersonRow]:
    """Each person as the screen shows them. A member's limits are read, and their default
    row created on first read; the caller commits."""
    expiries = await live_link_expiries(db, utcnow())
    rows = []
    for person in people:
        limits = (
            _limits(await get_or_create_settings(db, person.id))
            if person.role == UserRole.member
            else None
        )
        rows.append(
            PersonRow(
                id=person.id,
                displayName=person.display_name,
                access=_access(person),
                state=person_state(person),
                keepsShelves=person.keeps_shelves,
                lastSignInUtc=person.last_login_at_utc,
                isYou=person.id == admin.id,
                setupLinkExpiresUtc=expiries.get(person.id),
                assistantLimits=limits,
                letterboxdReadNothingUtc=(
                    person.letterboxd_read_nothing_utc if person.letterboxd_username else None
                ),
            )
        )
    return rows


async def _row(db: AsyncSession, person: Profile, admin: Profile) -> PersonRow:
    await db.flush()
    return (await _rows(db, [person], admin))[0]


async def _someone_not_an_admin(
    db: AsyncSession, person_id: uuid.UUID, admin: Profile, *, lock: bool = False
) -> Profile:
    """The person a change is for: never an admin, never the admin making it. ``lock`` holds
    their row until the transaction ends, so nothing changes it mid-erase."""
    person = await db.get(Profile, person_id, with_for_update=lock)
    if person is None or person.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No such person")
    if person.role == UserRole.admin or person.id == admin.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=NEVER_AN_ADMIN)
    return person


def _audit(db: AsyncSession, admin: Profile, person: Profile, changes: dict[str, Any]) -> None:
    record_action(
        db,
        user_id=admin.id,
        action_type="update",
        target_table="profiles",
        target_id=person.id,
        changes=changes,
    )


async def _issued(
    db: AsyncSession, person: Profile, admin: Profile, link: IssuedLink
) -> SetupLinkIssuedResponse:
    return SetupLinkIssuedResponse(
        person=await _row(db, person, admin), setupToken=link.token, expiresUtc=link.expires_at_utc
    )


@router.get("/admin/people", response_model=PeopleResponse)
async def list_people(admin: AdminUser, db: Database) -> PeopleResponse:
    """Everyone who can sign in or is waiting to, admins first, then by name."""
    people = list(
        (
            await db.execute(
                select(Profile)
                .where(Profile.deleted_at.is_(None))
                .order_by(Profile.role != UserRole.admin, Profile.display_name)
            )
        )
        .scalars()
        .all()
    )
    rows = await _rows(db, people, admin)
    await db.commit()
    return PeopleResponse(
        items=rows,
        houseMaximum=AssistantLimits(
            dailyMessageCap=MAX_MESSAGE_CAP, dailyCostCapUsd=f"{MAX_COST_CAP_USD:.2f}"
        ),
    )


@router.post(
    "/admin/people", response_model=SetupLinkIssuedResponse, status_code=status.HTTP_201_CREATED
)
async def add_person(
    payload: AddPersonRequest, admin: AdminUser, db: Database
) -> SetupLinkIssuedResponse:
    """A new person, as a member or with full access, waiting for setup, and their link."""
    name = tidy_display_name(payload.displayName)
    if not name:
        raise HTTPException(status_code=422, detail="A name is needed.")
    if has_hidden_characters(name):
        raise HTTPException(status_code=422, detail=HIDDEN_CHARACTERS)
    key = display_name_key(name)
    taken = {
        display_name_key(existing) for existing in (await db.scalars(select(Profile.display_name)))
    }
    if key in taken:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=NAME_TAKEN)

    person = Profile(
        id=uuid.uuid4(),
        display_name=name,
        role=_ACCESS_ROLES[payload.access],
        is_active=True,
        keeps_shelves=False,
        session_version=0,
    )
    db.add(person)
    try:
        await db.flush()
    except IntegrityError:
        # The case-insensitive index (migration 002) is the arbiter if two adds race.
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=NAME_TAKEN) from None
    record_action(
        db,
        user_id=admin.id,
        action_type="create",
        target_table="profiles",
        target_id=person.id,
        changes={"displayName": name, "access": payload.access},
    )
    link = await issue_link(db, person=person, by=admin)
    _audit(db, admin, person, {"setupLink": "issued"})
    response = await _issued(db, person, admin, link)
    await db.commit()
    return response


@router.patch("/admin/people/{person_id}", response_model=PersonRow)
async def change_person(
    person_id: uuid.UUID, payload: ChangePersonRequest, admin: AdminUser, db: Database
) -> PersonRow:
    """Member ↔ full access, and "keeps the shelves" for full access. A member keeps no
    shelves, so making someone a member switches it off."""
    person = await _someone_not_an_admin(db, person_id, admin)
    changes: dict[str, Any] = {}
    if payload.access is not None:
        role = _ACCESS_ROLES[payload.access]
        if role != person.role:
            changes["access"] = {"from": _access(person), "to": payload.access}
            person.role = role
    if person.role == UserRole.member and person.keeps_shelves:
        changes["keepsShelves"] = {"from": True, "to": False}
        person.keeps_shelves = False
    if payload.keepsShelves is not None and payload.keepsShelves != person.keeps_shelves:
        if payload.keepsShelves and person.role == UserRole.member:
            raise HTTPException(status_code=422, detail=MEMBERS_KEEP_NO_SHELVES)
        changes["keepsShelves"] = {"from": person.keeps_shelves, "to": payload.keepsShelves}
        person.keeps_shelves = payload.keepsShelves
    if changes:
        _audit(db, admin, person, changes)
    row = await _row(db, person, admin)
    await db.commit()
    return row


@router.post("/admin/people/{person_id}/pause", response_model=PersonRow)
async def pause_person(person_id: uuid.UUID, admin: AdminUser, db: Database) -> PersonRow:
    """Signed out at their next request, sent nothing, and their PIN refused until resumed.
    A live setup link is revoked too."""
    person = await _someone_not_an_admin(db, person_id, admin)
    if person.is_active:
        before = person_state(person)
        now = utcnow()
        person.is_active = False
        await sign_out_everywhere(db, person, now)
        await revoke_live_links(db, person.id, now)
        _audit(db, admin, person, {"state": {"from": before, "to": "paused"}})
    row = await _row(db, person, admin)
    await db.commit()
    return row


@router.post("/admin/people/{person_id}/resume", response_model=PersonRow)
async def resume_person(person_id: uuid.UUID, admin: AdminUser, db: Database) -> PersonRow:
    """Their PIN works again. Someone paused while waiting for setup needs a new link."""
    person = await _someone_not_an_admin(db, person_id, admin)
    if not person.is_active:
        person.is_active = True
        _audit(db, admin, person, {"state": {"from": "paused", "to": person_state(person)}})
    row = await _row(db, person, admin)
    await db.commit()
    return row


@router.post("/admin/people/{person_id}/reset", response_model=SetupLinkIssuedResponse)
async def reset_person(
    person_id: uuid.UUID, admin: AdminUser, db: Database
) -> SetupLinkIssuedResponse:
    """Clear the PIN, sign the person out everywhere, and issue a setup link, revoking any
    earlier one. For someone still waiting for setup this is simply a new link."""
    person = await _someone_not_an_admin(db, person_id, admin)
    if not person.is_active:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=RESUME_FIRST)
    now = utcnow()
    changes: dict[str, Any] = {"setupLink": "issued"}
    if person.pin_hash is not None:
        changes["pin"] = "reset"
    person.pin_hash = None
    person.failed_login_count = 0
    person.locked_until_utc = None
    await sign_out_everywhere(db, person, now)
    link = await issue_link(db, person=person, by=admin, now=now)
    _audit(db, admin, person, changes)
    response = await _issued(db, person, admin, link)
    await db.commit()
    return response


@router.put("/admin/people/{person_id}/assistant-limits", response_model=PersonRow)
async def set_assistant_limits(
    person_id: uuid.UUID, payload: AssistantLimitsRequest, admin: AdminUser, db: Database
) -> PersonRow:
    """A member's daily messages and spend, within the house maximum. Anyone with full access
    sets their own, so this refuses them."""
    person = await _someone_not_an_admin(db, person_id, admin)
    if person.role != UserRole.member:
        raise HTTPException(status_code=422, detail=ONLY_MEMBERS_LIMITS)
    settings = await get_or_create_settings(db, person.id)
    changes: dict[str, Any] = {}
    if (
        payload.dailyMessageCap is not None
        and payload.dailyMessageCap != settings.daily_message_cap
    ):
        changes["dailyMessageCap"] = {
            "from": settings.daily_message_cap,
            "to": payload.dailyMessageCap,
        }
        settings.daily_message_cap = payload.dailyMessageCap
    if payload.dailyCostCapUsd is not None and payload.dailyCostCapUsd != Decimal(
        settings.daily_cost_cap_usd
    ):
        changes["dailyCostCapUsd"] = {
            "from": f"{Decimal(settings.daily_cost_cap_usd):.2f}",
            "to": f"{payload.dailyCostCapUsd:.2f}",
        }
        settings.daily_cost_cap_usd = payload.dailyCostCapUsd
    if changes:
        record_action(
            db,
            user_id=admin.id,
            action_type="update",
            target_table="ai_settings",
            target_id=settings.id,
            changes={"person": str(person.id), **changes},
        )
    row = await _row(db, person, admin)
    await db.commit()
    return row


def _lines(plan: ErasePlan) -> list[EraseLine]:
    return [
        EraseLine(
            table=line.table,
            effect=line.effect,
            count=line.count,
            others=line.others,
            label=line.label,
        )
        for line in plan.lines
    ]


@router.get("/admin/people/{person_id}/erase", response_model=ErasePlanResponse)
async def erase_plan(person_id: uuid.UUID, admin: AdminUser, db: Database) -> ErasePlanResponse:
    """The dry run for "Remove and erase": what would go, per table, and what stops it. Reads
    only; nothing is written."""
    person = await _someone_not_an_admin(db, person_id, admin)
    plan = await plan_erase(db, person)
    return ErasePlanResponse(
        personId=person.id,
        displayName=person.display_name,
        access=plan.access,
        lines=_lines(plan),
        total=plan.total,
        blockers=plan.blockers,
        fingerprint=plan.fingerprint,
    )


@router.post("/admin/people/{person_id}/erase", response_model=ErasedResponse)
async def erase_person(
    person_id: uuid.UUID, payload: EraseRequest, admin: AdminUser, db: Database
) -> ErasedResponse:
    """Erase a paused person at the dry run's exact counts, in one audited transaction.
    Refused (409) while they are active or a disc is lent to them, or when the counts have
    changed since the dry run; refused (422) unless their name is typed."""
    person = await _someone_not_an_admin(db, person_id, admin, lock=True)
    if display_name_key(payload.confirmName) != display_name_key(person.display_name):
        raise HTTPException(status_code=422, detail=NAME_MISMATCH)
    try:
        plan = await erase(db, person, admin, fingerprint=payload.fingerprint)
    except EraseRefused as refused:
        # Refused before anything was written; the row lock ends with the request.
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(refused)) from None
    await db.commit()
    return ErasedResponse(
        personId=plan.person_id, access=plan.access, lines=_lines(plan), total=plan.total
    )
