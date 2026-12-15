"""One-time setup links, and the rest of what the People screen does to a person (AJ3, #411).

**A setup link** is the house standard's single-use activation link: 256 random bits, shown to
the admin once, carried in the URL's fragment (``/setup#…``) so it reaches no server log, and
stored only as a SHA-256 digest. It works once, for 48 hours, and a person has one live link at
most: issuing one revokes the last. A wrong, used, expired or revoked link is refused in one
sentence that does not say which.

**Signing out everywhere** raises the person's session version, which refuses every access
token issued before (``src.auth.get_current_user``), and revokes every refresh token. Pausing a
person and resetting their PIN both do it.

**Display names** stay unique however they are written: two names are the same when the house's
one sameness rule, ``title_key.fold``, makes them equal, so case, accents, punctuation,
full-width letters and runs of spaces cannot make a second "Alex" (AG7 keeps every such rule in
one place). A name holding a control or invisible character (a zero-width space, say) is
refused, so two names cannot differ only in what nobody can see. A name is stored as typed,
trimmed and with runs of spaces made one, and sign-in still matches it as stored, ignoring case.
"""

from __future__ import annotations

import secrets
import unicodedata
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import ColumnElement, Select, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import hash_token
from src.clock import utcnow
from src.models.profile import SETUP_LINK_TTL_HOURS, Profile, RefreshToken, SetupLink
from src.schemas.people_admin import PersonState
from src.services.title_key import fold

#: The one refusal for a link that does not work, whichever way it does not.
SETUP_LINK_REFUSAL = "This setup link doesn't work. Ask for a new one."


@dataclass(frozen=True)
class IssuedLink:
    """A new link's token, which the admin sees once, and when it stops working."""

    token: str
    expires_at_utc: datetime


def new_setup_token() -> str:
    """256 random bits, URL-safe: 43 characters."""
    return secrets.token_urlsafe(32)


def tidy_display_name(raw: str) -> str:
    """The name as stored and as looked up: trimmed, inner runs of spaces made one."""
    return " ".join(raw.split())


def display_name_key(name: str) -> str:
    """What two names must not share: the name as ``fold`` reduces it."""
    return fold(tidy_display_name(name))


def has_hidden_characters(name: str) -> bool:
    """Whether a tidy name holds a control, format or other invisible character."""
    return any(unicodedata.category(character).startswith("C") for character in name)


def person_state(person: Profile) -> PersonState:
    """``paused``, ``waiting`` (for setup: no PIN yet) or ``active``."""
    if not person.is_active:
        return "paused"
    if person.pin_hash is None:
        return "waiting"
    return "active"


async def sign_out_everywhere(db: AsyncSession, person: Profile, now: datetime) -> None:
    """Refuse every token issued to ``person`` so far, at their next request."""
    person.session_version += 1
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == person.id, RefreshToken.revoked_at_utc.is_(None))
        .values(revoked_at_utc=now)
        .execution_options(synchronize_session=False)
    )


async def revoke_live_links(db: AsyncSession, profile_id: uuid.UUID, now: datetime) -> None:
    """Revoke ``profile_id``'s unused links, expired ones included."""
    await db.execute(
        update(SetupLink)
        .where(
            SetupLink.profile_id == profile_id,
            SetupLink.used_at_utc.is_(None),
            SetupLink.revoked_at_utc.is_(None),
        )
        .values(revoked_at_utc=now)
        .execution_options(synchronize_session=False)
    )


async def issue_link(
    db: AsyncSession, *, person: Profile, by: Profile, now: datetime | None = None
) -> IssuedLink:
    """A new link for ``person``, revoking any they had. Staged on ``db``, not committed."""
    now = now or utcnow()
    await revoke_live_links(db, person.id, now)
    token = new_setup_token()
    expires = now + timedelta(hours=SETUP_LINK_TTL_HOURS)
    db.add(
        SetupLink(
            id=uuid.uuid4(),
            profile_id=person.id,
            token_hash=hash_token(token),
            created_at_utc=now,
            expires_at_utc=expires,
            created_by=by.id,
        )
    )
    return IssuedLink(token=token, expires_at_utc=expires)


async def live_link_expiries(db: AsyncSession, now: datetime) -> dict[uuid.UUID, datetime]:
    """Each person's live link's expiry, never the link: the People screen shows only this."""
    rows = await db.execute(
        select(SetupLink.profile_id, SetupLink.expires_at_utc).where(
            SetupLink.used_at_utc.is_(None),
            SetupLink.revoked_at_utc.is_(None),
            SetupLink.expires_at_utc > now,
        )
    )
    return {profile_id: expires for profile_id, expires in rows.all()}


def _works(token: str, now: datetime) -> tuple[ColumnElement[bool], ...]:
    """The conditions a link must meet to work: its digest, unused, unrevoked, unexpired."""
    return (
        SetupLink.token_hash == hash_token(token),
        SetupLink.used_at_utc.is_(None),
        SetupLink.revoked_at_utc.is_(None),
        SetupLink.expires_at_utc > now,
    )


def _signable() -> Select[tuple[uuid.UUID]]:
    """People a link may sign in: active and not deleted. A paused person's link fails."""
    return select(Profile.id).where(Profile.is_active.is_(True), Profile.deleted_at.is_(None))


async def whose_link(db: AsyncSession, token: str, now: datetime | None = None) -> Profile | None:
    """The person a working link is for, without spending it; ``None`` if it does not work."""
    now = now or utcnow()
    result = await db.execute(
        select(Profile)
        .join(SetupLink, SetupLink.profile_id == Profile.id)
        .where(*_works(token, now), SetupLink.profile_id.in_(_signable()))
    )
    return result.scalar_one_or_none()


async def use_link(db: AsyncSession, token: str, now: datetime | None = None) -> Profile | None:
    """Spend a working link, once, and return its person; ``None`` if it does not work.

    One ``UPDATE`` that only a working link matches, so two uses racing cannot both succeed:
    the second finds it used. Staged on ``db``: the caller commits it with the new PIN.
    """
    now = now or utcnow()
    result = await db.execute(
        update(SetupLink)
        .where(*_works(token, now), SetupLink.profile_id.in_(_signable()))
        .values(used_at_utc=now)
        .returning(SetupLink.profile_id)
        .execution_options(synchronize_session=False)
    )
    profile_id = result.scalar_one_or_none()
    if profile_id is None:
        return None
    return await db.get(Profile, profile_id)
