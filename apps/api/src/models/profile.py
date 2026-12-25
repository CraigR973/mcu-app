"""The people who can sign in, and nobody else.

MCU has no public sign-up (`DECISIONS.md` #11). Craig and Mark were seeded by migration; since
Group AJ (#411) an admin adds anyone else, as a member or with full access.
"""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import Boolean, ColumnElement, DateTime, Enum, ForeignKey, Integer, String, and_
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import UTC_NOW, Base, UpdatedAtMixin, UUIDPrimaryKeyMixin

#: Longest display name accepted at login. Also the width of the column, so a name that
#: fits in one fits in the other and login cannot 500 on a `DataError`.
DISPLAY_NAME_MAX_LENGTH = 100

#: A bcrypt hash is 60 characters. Sized exactly so a non-bcrypt value cannot be stored
#: and later handed to `checkpw`.
BCRYPT_HASH_LENGTH = 60


class UserRole(StrEnum):
    """Who may do what (AJ1, #411).

    ``admin`` (Craig) runs the app; ``viewer`` (Mark) has **full access**: every write but the
    admin's own. ``member`` browses the shared collection and keeps their own diary, nights and
    trips, but changes no discs or wants. The name ``viewer`` predates members and stays, as
    renaming an enum value would rewrite every token and test that names it.
    """

    admin = "admin"
    viewer = "viewer"
    member = "member"


#: The roles that may make every write but the admin's own: the ``FullAccessUser`` gate.
FULL_ACCESS_ROLES = frozenset({UserRole.admin, UserRole.viewer})


class Profile(Base, UUIDPrimaryKeyMixin, UpdatedAtMixin):
    __tablename__ = "profiles"

    #: Typed at login in place of an email address. Unique and compared
    #: case-insensitively — see the functional unique index in migration 002, which is
    #: what actually enforces it; a plain `unique=True` here would let "Craig" and
    #: "craig" both exist and make login ambiguous.
    display_name: Mapped[str] = mapped_column(
        String(DISPLAY_NAME_MAX_LENGTH), nullable=False, index=True
    )

    #: The bcrypt hash of this person's PIN, or ``NULL`` for **no credential**.
    #:
    #: ``NULL`` is the state both profiles are seeded in, and it means the account
    #: cannot be signed into *at all* — not that it can be signed into with anything.
    #: Every read path must say which of the two it means; :func:`src.auth.verify_pin`
    #: returns ``False`` for ``NULL`` rather than reaching bcrypt with a ``None``.
    pin_hash: Mapped[str | None] = mapped_column(String(BCRYPT_HASH_LENGTH), nullable=True)

    role: Mapped[UserRole] = mapped_column(
        # `create_type=False`: migration 002 owns this type's lifecycle, not the model.
        Enum(UserRole, name="user_role", create_type=False),
        nullable=False,
        server_default=UserRole.viewer.value,
    )

    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    #: Consecutive failed PIN attempts. Reset to 0 on any successful login.
    #:
    #: This is the **durable** half of the lockout and the reason the acceptance
    #: criterion holds: it lives in Postgres, so a process restart does not hand an
    #: attacker a fresh five attempts. `app-starter` declares the same two fields and
    #: never enforces them (`DECISIONS.md` #11) — here the login route writes both on
    #: a session of its own so the charge survives the handler's rollback.
    failed_login_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    #: When the current lockout expires, or ``NULL`` when not locked.
    locked_until_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), nullable=True
    )
    #: Batch X2 (DS44-05): locks in a row, each within a day of the last, and when the last
    #: began. Each further lock in a day lasts longer (``auth.LOCKOUT_STEPS``), and the daily
    #: check names a lock in the last day to Craig.
    lockout_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    last_lockout_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), nullable=True
    )

    last_login_at_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), nullable=True
    )

    #: When this person finished the setup wizard, or ``NULL`` if they have not.
    #:
    #: A timestamp rather than a boolean so "have they finished?" and "when?" cost one
    #: column between them. The wizard's April version stored this in a Supabase column
    #: that no longer exists, which is why Batch 3 removed the wizard rather than ship one
    #: whose completion saved nowhere (`DECISIONS.md` #27).
    onboarding_completed_at_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), nullable=True
    )

    #: §7.1's "user's streaming_region" — ISO 3166-1 alpha-2, the key TMDB's
    #: ``watch/providers`` map uses. Not to be confused with
    #: ``collection_items.region_code``, which is a disc's Blu-ray region.
    #:
    #: A CHECK enforces the shape, because TMDB answers an unrecognised key with an empty
    #: map rather than an error — a lower-cased "gb" would make every film appear to be
    #: streaming nowhere, and nothing would say why.
    streaming_region: Mapped[str] = mapped_column(String(2), nullable=False, server_default="GB")

    #: Batch S5. This person's **public** Letterboxd username, or NULL if they have not
    #: given one. `CraigR973` and `markr973` as of 2026-09-14, both diaries already public.
    #:
    #: **Not a credential**, and there is deliberately nowhere to put one: `DECISIONS.md`
    #: #161 rules out any design where a Letterboxd password reaches this app. A CHECK
    #: holds it to Letterboxd's own username alphabet, which also means nothing that looks
    #: like a path segment or a full URL can reach the feed URL builder.
    letterboxd_username: Mapped[str | None] = mapped_column(String(64), nullable=True)

    #: AS5 (UX62-05). When a sync of this username last read **no diary entries at all**: a wrong
    #: name, a private diary, or nothing logged yet, which Letterboxd's feed does not tell apart.
    #: Set by a sync that reads none, cleared by one that reads any and when the username
    #: changes, so it always speaks of the name now saved. Their Watch history and the admin's
    #: People screen say so; before, an empty diary was explained to nobody. Not a credential.
    letterboxd_read_nothing_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), nullable=True
    )

    #: AJ1 (#411). Whether this person keeps the shelves beside the admins: puts discs back,
    #: hands them over, and is asked about wants. It replaced #306's binding of those jobs to
    #: Mark's id, and is set for Mark once, by migration 085. A check holds that no member
    #: keeps the shelves.
    keeps_shelves: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")

    #: AJ3 (#411). Every access token carries the version it was issued under, and
    #: ``get_current_user`` refuses one from an older version. Pausing a person or resetting
    #: their PIN raises it, so they are signed out on every device at their next request,
    #: not when a 24-hour token runs out. A token with no version counts as 0.
    session_version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"<Profile {self.display_name} ({self.role})>"


def present() -> ColumnElement[bool]:
    """AS6 (PV59-03): someone still here, neither paused nor removed. Home's rows and the activity
    feed show only them: a paused person's name and counts stayed in Most rewatched and Recent
    activity, and their name there led to a page that answered "No such person"."""
    return and_(Profile.is_active.is_(True), Profile.deleted_at.is_(None))


class RefreshToken(Base, UUIDPrimaryKeyMixin):
    """One row per issued refresh token, storing only a SHA-256 digest of it.

    The raw token is returned to the client once and never persisted, so a database
    read cannot mint a session. Rotation revokes the old row and inserts a new one, which
    makes a replayed token detectable rather than merely expired.
    """

    __tablename__ = "refresh_tokens"

    #: ``CASCADE`` because a deleted profile's sessions must not outlive it. Profiles
    #: are soft-deleted in normal operation, and ``get_current_user`` filters those
    #: out, so this fires only on a genuine hard delete.
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    #: SHA-256 hex digest — 64 characters, fixed.
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)

    expires_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=False), nullable=False)

    #: Set when the token is rotated or the session is logged out. A row with a
    #: non-``NULL`` value here is spent and must never mint an access token again.
    revoked_at_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)

    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=False), nullable=False)


#: How long a setup link works once issued (#411).
SETUP_LINK_TTL_HOURS = 48


class SetupLink(Base, UUIDPrimaryKeyMixin):
    """A one-time setup link (AJ3, #411): how a person the admin added chooses their PIN.

    The house standard's single-use activation link. The raw token, 256 random bits, is shown
    to the admin once and travels in the URL's fragment (``/setup#…``), so it reaches no
    server log; only its SHA-256 digest is stored, so a database read cannot sign anyone in.
    Used once, expiring after :data:`SETUP_LINK_TTL_HOURS`, and one live link per person: a
    partial unique index (migration 086) holds it, so issuing a link revokes the last first.
    **A credential:** granted to no database role and listed in ``CREDENTIAL_TABLES``.
    """

    __tablename__ = "setup_links"

    profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    #: SHA-256 hex digest of the raw token: 64 characters, fixed.
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    created_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), nullable=False, server_default=UTC_NOW
    )
    expires_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=False), nullable=False)
    #: Set once, when the person chooses their PIN through it.
    used_at_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    #: Set when a newer link replaces it, or the person is paused.
    revoked_at_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True
    )
