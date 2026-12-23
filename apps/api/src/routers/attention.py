"""What has stopped, for Craig — Batch X2 (DS44-01, UX48-02). Since AF1 (#372) Home shows these
as rows labelled App in Craig's Needs you, and a "Tell Craig" line as a row from its sender.

**It reads operational problems the daily check recorded**
(`services/health_checks.py`, run at 08:00 inside the reminders job), so it works when push
is what broke, and adds one problem of its own: the check itself not having run for more
than a day, which nothing else could say.

Identification warnings are reconciled against the current actionable lists on every read.
This does not record a check, change the daily heartbeat or queue a notification.

Admin only: the problems are operational, and Mark has nothing to act on.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select

from src.auth import AdminUser, CurrentUser, SignedInUser
from src.clock import utcnow
from src.models.craig_note import CraigNote
from src.models.profile import Profile
from src.routers.movies import Database
from src.schemas.attention import (
    AttentionItemResponse,
    AttentionResponse,
    NoteRequest,
    OwnAttentionResponse,
)
from src.services.health_checks import (
    CHECK_STALE_AFTER,
    current_problems,
    day,
    last_checked,
)
from src.services.own_phone import notification_trouble

router = APIRouter(prefix="/api/v1", tags=["attention"])


def _phone_owner(key: str) -> uuid.UUID | None:
    """Whose phone a ``person:<id>:notifications`` check is about, or ``None`` for any other."""
    parts = key.split(":")
    if len(parts) != 3 or parts[0] != "person" or parts[2] != "notifications":
        return None
    try:
        return uuid.UUID(parts[1])
    except ValueError:
        return None


@router.get("/attention", response_model=AttentionResponse)
async def attention(_user: AdminUser, db: Database) -> AttentionResponse:
    """The problems the last daily check found, oldest first, and whether it is running."""
    now = utcnow()
    checked = await last_checked(db)
    # What a person asked Craig, ahead of what the check found: someone is waiting on it.
    notes = (
        await db.execute(
            select(CraigNote, Profile.display_name)
            .outerjoin(Profile, Profile.id == CraigNote.from_user_id)
            .where(CraigNote.cleared_utc.is_(None))
            .order_by(CraigNote.created_utc)
        )
    ).all()
    items = [
        AttentionItemResponse(
            key=f"note:{note.id}",
            message=f"{name or 'Someone'} says: {note.body}",
            since=note.created_utc,
            noteId=note.id,
            fromProfileId=note.from_user_id if name else None,
            fromName=name,
            body=note.body,
        )
        for note, name in notes
    ]
    problems = await current_problems(db, now=now)
    # AQ3 (#446): a phone not getting notifications is its owner's to fix.
    about = {row.check_key: _phone_owner(row.check_key) for row in problems}
    wanted = {person for person in about.values() if person is not None}
    names: dict[uuid.UUID, str] = {}
    if wanted:
        rows = await db.execute(
            select(Profile.id, Profile.display_name).where(Profile.id.in_(wanted))
        )
        names = {person_id: name for person_id, name in rows.all()}
    for row in problems:
        person = about[row.check_key]
        # A person since removed is nobody's to fix: their row stays the app's.
        known = person if person is not None and person in names else None
        items.append(
            AttentionItemResponse(
                key=row.check_key,
                message=row.message or "",
                since=row.failing_since_utc,
                aboutProfileId=known,
                aboutName=names[known] if known is not None else None,
            )
        )
    if checked is None or checked < now - CHECK_STALE_AFTER:
        when = f"since {day(checked)}" if checked is not None else "yet"
        items.insert(
            0,
            AttentionItemResponse(key="check:stale", message=f"The daily check hasn't run {when}."),
        )
    return AttentionResponse(items=items, checkedAt=checked)


@router.get("/attention/mine", response_model=OwnAttentionResponse)
async def own_attention(user: CurrentUser, db: Database) -> OwnAttentionResponse:
    """AG3 (UX54-02): the one thing the daily check finds about a person that is theirs to fix,
    their own phone not getting notifications, said to them on their own Home. Open to both
    people; it reads only the caller's own devices and notifications."""
    trouble = await notification_trouble(db, user, utcnow())
    if trouble is None:
        return OwnAttentionResponse()
    return OwnAttentionResponse(
        notifications="noDevice" if trouble[0] == "noDevice" else "undelivered"
    )


#: Open lines one person may have waiting at once. Enough to say a few things, too few for a
#: stuck finger to fill Craig's Home.
MAX_OPEN_NOTES = 5


@router.post("/attention/notes", status_code=status.HTTP_204_NO_CONTENT)
async def tell_craig(payload: NoteRequest, user: SignedInUser, db: Database) -> None:
    """A line from the person asking, for Craig's Needs you (Batch X12a; a row there since AF1).

    Open to both people, so it works for Craig too; the You page offers it to Mark.
    """
    waiting = await db.scalar(
        select(func.count(CraigNote.id)).where(
            CraigNote.from_user_id == user.id, CraigNote.cleared_utc.is_(None)
        )
    )
    if (waiting or 0) >= MAX_OPEN_NOTES:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Craig has not cleared your earlier notes yet.",
        )
    db.add(
        CraigNote(id=uuid.uuid4(), from_user_id=user.id, body=payload.message, created_utc=utcnow())
    )
    await db.commit()


@router.delete("/attention/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def clear_note(note_id: uuid.UUID, _user: AdminUser, db: Database) -> None:
    """Craig has read it. The row stays in the table, cleared, as a record."""
    note = await db.get(CraigNote, note_id)
    if note is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No such note")
    if note.cleared_utc is None:
        note.cleared_utc = utcnow()
        await db.commit()
