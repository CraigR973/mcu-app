"""Login, refresh, logout, and PIN management.

**There is no sign-up route and there must never be one** (`DECISIONS.md` #11). The two
profiles are created by migration `002` with ``pin_hash = NULL``; each person sets their
own PIN through ``POST /api/v1/auth/pin``, which is the only path that writes a hash.
"""

import uuid
from datetime import UTC, datetime
from typing import Annotated, Literal

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import (
    ACCESS_TTL,
    LOCKOUT_MEMORY,
    MAX_FAILED_ATTEMPTS,
    PIN_MAX_LENGTH,
    PIN_MIN_LENGTH,
    REFRESH_TTL,
    CurrentUser,
    SignedInUser,
    _utcnow,
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    generate_opaque_token,
    hash_pin,
    hash_token,
    is_weak_pin,
    lockout_for,
    split_refresh_token,
    verify_pin,
)
from src.database import get_db, get_limiter_db
from src.models.profile import (
    DISPLAY_NAME_MAX_LENGTH,
    Profile,
    RefreshToken,
    UserRole,
)
from src.rate_limit import (
    LOGIN_LIMIT,
    SETUP_LINK_LIMIT,
    DurableLoginLimit,
    client_address,
    enforce_durable_limit,
)
from src.services.audit import record_action
from src.services.setup_links import (
    SETUP_LINK_REFUSAL,
    tidy_display_name,
    use_link,
    whose_link,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

log: structlog.stdlib.BoundLogger = structlog.get_logger(__name__)

#: A real bcrypt hash of a value nothing can supply, checked against when the display
#: name is unknown. Without it, an unknown name returns before bcrypt runs and a known
#: one returns after — roughly 100 ms of difference that enumerates the two accounts.
_DUMMY_HASH = hash_pin("0" * PIN_MAX_LENGTH)

#: Identical text for "no such name" and "wrong PIN". The distinction is deliberately
#: not offered; the two cases differ only in whether the timing padding above ran.
_BAD_CREDENTIALS = "Invalid display name or PIN"


def _validate_pin(pin: str) -> str:
    if not pin.isdigit():
        raise ValueError("PIN must be digits only")
    if not PIN_MIN_LENGTH <= len(pin) <= PIN_MAX_LENGTH:
        raise ValueError(f"PIN must be {PIN_MIN_LENGTH}-{PIN_MAX_LENGTH} digits")
    if is_weak_pin(pin):
        raise ValueError("PIN is too common — choose another")
    return pin


class LoginRequest(BaseModel):
    displayName: str = Field(min_length=1, max_length=DISPLAY_NAME_MAX_LENGTH)
    pin: str = Field(min_length=PIN_MIN_LENGTH, max_length=PIN_MAX_LENGTH)


class TokenPair(BaseModel):
    accessToken: str
    refreshToken: str
    tokenType: Literal["bearer"] = "bearer"
    #: Seconds; always the access token's 24 hours. Bounded so the web's schema, which
    #: refuses zero, is held to what the API says it sends (AJ3's contract check found it).
    expiresIn: int = Field(gt=0)


class RefreshRequest(BaseModel):
    refreshToken: str


class LogoutRequest(BaseModel):
    refreshToken: str


class ProfileResponse(BaseModel):
    id: uuid.UUID
    displayName: str
    role: UserRole
    hasPin: bool
    #: Whether this person has finished the setup wizard. A boolean on the wire even
    #: though the column is a timestamp: the client's only question is whether to show
    #: the wizard, and the timestamp is for us.
    onboardingCompleted: bool = False


class SetPinRequest(BaseModel):
    #: ``None`` when the profile has no credential yet — the seeded state. Supplying the
    #: wrong current PIN is rejected; omitting it when one exists is also rejected.
    currentPin: str | None = None
    newPin: str

    @field_validator("newPin")
    @classmethod
    def _check_new_pin(cls, value: str) -> str:
        return _validate_pin(value)


async def _issue_tokens(db: AsyncSession, profile: Profile) -> TokenPair:
    """Mint an access token and a fresh refresh row.

    The raw refresh token is returned here and never stored — only its SHA-256 digest
    reaches the database.
    """
    raw_refresh = generate_opaque_token()
    record = RefreshToken(
        id=uuid.uuid4(),
        user_id=profile.id,
        token_hash=hash_token(raw_refresh),
        expires_at_utc=_utcnow() + REFRESH_TTL,
        created_at_utc=_utcnow(),
    )
    db.add(record)
    await db.commit()

    return TokenPair(
        accessToken=create_access_token(profile.id, profile.role, profile.session_version),
        # Signed with the refresh secret and carrying the row id, so a token whose row
        # has been revoked is rejected even though its signature is still valid.
        refreshToken=create_refresh_token(profile.id, record.id) + "." + raw_refresh,
        expiresIn=int(ACCESS_TTL.total_seconds()),
    )


def _wait_words(remaining: int) -> str:
    """How long a lock has left, in words. A lock can last a day since Batch X2, and
    "1441 minutes" is not an answer."""
    minutes = remaining // 60 + 1
    return f"{minutes} minutes" if minutes <= 90 else f"{-(-minutes // 60)} hours"


async def _record_failed_attempt(limiter_db: AsyncSession, profile_id: uuid.UUID) -> None:
    """Charge a failed attempt against the profile and lock it at the threshold.

    On ``limiter_db`` — a session of its own — and committed immediately, because the
    login handler's own transaction rolls back on a bad PIN and an attempt has to be
    counted either way. This is the half `app-starter` declares and never enforces
    (`DECISIONS.md` #11), and the reason the lock survives a process restart: the count
    is a Postgres row, not a number in RAM.
    """
    profile = await limiter_db.get(Profile, profile_id)
    if profile is None:  # pragma: no cover - profile was read moments earlier
        return

    profile.failed_login_count += 1
    if profile.failed_login_count >= MAX_FAILED_ATTEMPTS:
        now = _utcnow()
        # Batch X2: a lock within a day of the last is the next step up (15 minutes, 1 hour,
        # 4 hours, 24 hours); the daily check names any lock of the last day to Craig.
        recent = profile.last_lockout_utc is not None and (
            profile.last_lockout_utc > now - LOCKOUT_MEMORY
        )
        profile.lockout_count = profile.lockout_count + 1 if recent else 1
        profile.last_lockout_utc = now
        duration = lockout_for(profile.lockout_count)
        profile.locked_until_utc = now + duration
        # Reset the count with the lock so the window after it starts clean rather than
        # locking again on the first subsequent mistake.
        profile.failed_login_count = 0
        log.warning(
            "profile locked",
            profile_id=str(profile_id),
            minutes=int(duration.total_seconds() // 60),
            lock_in_a_row=profile.lockout_count,
        )
    await limiter_db.commit()


@router.post("/login", response_model=TokenPair)
async def login(
    request: Request,
    payload: LoginRequest,
    _limit: DurableLoginLimit,
    db: Annotated[AsyncSession, Depends(get_db)],
    limiter_db: Annotated[AsyncSession, Depends(get_limiter_db)],
) -> TokenPair:
    # AJ3 (#411): the name as the People screen stores it, so "alex " finds Alex.
    typed = tidy_display_name(payload.displayName)
    result = await db.execute(
        select(Profile).where(
            func.lower(Profile.display_name) == typed.lower(),
            Profile.deleted_at.is_(None),
            Profile.is_active.is_(True),
        )
    )
    profile = result.scalar_one_or_none()

    if profile is None:
        # Pay the same bcrypt cost an existing profile would, then fail identically.
        verify_pin(payload.pin, _DUMMY_HASH)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=_BAD_CREDENTIALS)

    now = _utcnow()
    if profile.locked_until_utc is not None and profile.locked_until_utc > now:
        remaining = int((profile.locked_until_utc - now).total_seconds())
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail=f"Account locked. Try again in {_wait_words(remaining)}.",
            headers={"Retry-After": str(remaining)},
        )

    if profile.pin_hash is None:
        # Distinguished from a wrong PIN on purpose: with no sign-up flow, "no credential
        # yet" is otherwise indistinguishable from a broken login. Since AJ3 (#411) it is
        # everyone the admin has added who has not yet opened their setup link, or whose
        # PIN was reset: the link is the way in, so the answer says so.
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No PIN yet. Open the setup link you were sent to choose one.",
        )

    if not verify_pin(payload.pin, profile.pin_hash):
        await _record_failed_attempt(limiter_db, profile.id)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=_BAD_CREDENTIALS)

    profile.failed_login_count = 0
    profile.locked_until_utc = None
    profile.last_login_at_utc = now
    tokens = await _issue_tokens(db, profile)
    log.info("login succeeded", profile_id=str(profile.id))
    return tokens


@router.post("/refresh", response_model=TokenPair)
async def refresh(
    payload: RefreshRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TokenPair:
    """Exchange a refresh token for a new pair, revoking the one presented.

    Rotation on every use: the presented row is revoked before the replacement is
    issued, so a token used twice fails the second time even within its 30-day life.

    **Both halves are checked.** The opaque half finds the row; the signed half must verify
    against the refresh secret and name that same row and that same person. Until 23 Sep
    2026 the signed half was never read, and the opaque half was read wrongly, so no
    renewal ever succeeded (`DECISIONS.md` #200, :func:`src.auth.split_refresh_token`).
    """
    parts = split_refresh_token(payload.refreshToken)
    if parts is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token"
        )
    signed, opaque = parts
    claims = decode_refresh_token(signed)

    result = await db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(opaque))
    )
    record = result.scalar_one_or_none()
    now = _utcnow()
    if (
        record is None
        or record.revoked_at_utc is not None
        or record.expires_at_utc <= now
        # A valid signature on *another* row's claims is still not this row's token.
        or claims.get("jti") != str(record.id)
        or claims.get("sub") != str(record.user_id)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token"
        )

    profile = await db.get(Profile, record.user_id)
    if profile is None or profile.deleted_at is not None or not profile.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token"
        )

    record.revoked_at_utc = now
    return await _issue_tokens(db, profile)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    payload: LogoutRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """Revoke a refresh token. Idempotent — an unknown token is not an error.

    Only the opaque half is needed to find the row, and the signed half is deliberately
    not verified: signing out must still revoke a token whose signature has expired.
    Until 23 Sep 2026 this split at the first dot, like ``refresh``, so it never found a
    row and no sign-out ever revoked anything (`DECISIONS.md` #200).
    """
    parts = split_refresh_token(payload.refreshToken)
    if parts is None:
        return
    _, opaque = parts
    result = await db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(opaque))
    )
    record = result.scalar_one_or_none()
    if record is not None and record.revoked_at_utc is None:
        record.revoked_at_utc = _utcnow()
        await db.commit()


def _profile_response(user: Profile) -> ProfileResponse:
    return ProfileResponse(
        id=user.id,
        displayName=user.display_name,
        role=user.role,
        hasPin=user.pin_hash is not None,
        onboardingCompleted=user.onboarding_completed_at_utc is not None,
    )


@router.get("/me", response_model=ProfileResponse)
async def me(user: CurrentUser) -> ProfileResponse:
    return _profile_response(user)


@router.post("/onboarding/complete", response_model=ProfileResponse)
async def complete_onboarding(
    user: SignedInUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ProfileResponse:
    """Mark the setup wizard finished.

    Idempotent, and deliberately **keeps the first timestamp**: re-running the wizard
    from settings later should not rewrite when this person actually got set up. Phase
    2.8 asks for the flow to be skippable, and skipping to the end is still finishing —
    the wizard offers nothing that has to be done, so there is no half-complete state to
    represent.
    """
    if user.onboarding_completed_at_utc is None:
        user.onboarding_completed_at_utc = datetime.now(UTC).replace(tzinfo=None)
        await db.commit()
        await db.refresh(user)
    return _profile_response(user)


@router.post("/pin", status_code=status.HTTP_204_NO_CONTENT)
async def set_pin(
    request: Request,
    payload: SetPinRequest,
    user: SignedInUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    limiter_db: Annotated[AsyncSession, Depends(get_limiter_db)],
) -> None:
    """Set or change the caller's own PIN. Never anybody else's.

    Reachable only with a valid access token, which for a profile in the seeded
    ``pin_hash = NULL`` state means the first PIN is set through an admin-minted token
    rather than by anyone who knows the display name.

    **A guess of the current PIN is a login attempt** (AG9, DS50-02). Before, this route took
    unlimited guesses: whoever held a stolen access token (24 hours, in the browser's
    storage) could try every PIN, set a new one and sign the owner out for good, with no
    lock on the daily check's list. Now it carries the login's durable limit, keyed on the
    profile and address, refuses while the profile is locked, and a wrong current PIN is
    charged to the same count as a wrong login PIN, locking at the same threshold.
    """
    if user.pin_hash is not None:
        await enforce_durable_limit(
            request, limiter_db, f"pin:{user.id}:{client_address(request)}", LOGIN_LIMIT
        )
        now = _utcnow()
        if user.locked_until_utc is not None and user.locked_until_utc > now:
            remaining = int((user.locked_until_utc - now).total_seconds())
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail=f"Account locked. Try again in {_wait_words(remaining)}.",
                headers={"Retry-After": str(remaining)},
            )
        if payload.currentPin is None or not verify_pin(payload.currentPin, user.pin_hash):
            await _record_failed_attempt(limiter_db, user.id)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Current PIN is incorrect"
            )

    profile = await db.get(Profile, user.id)
    if profile is None:  # pragma: no cover - the dependency just loaded it
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")

    profile.pin_hash = hash_pin(payload.newPin)
    profile.failed_login_count = 0
    profile.locked_until_utc = None

    # Every existing session is invalidated: a PIN change is what someone does when they
    # think a credential is compromised, and leaving 30-day refresh rows alive would make
    # the change cosmetic.
    existing = await db.execute(
        select(RefreshToken).where(
            RefreshToken.user_id == user.id, RefreshToken.revoked_at_utc.is_(None)
        )
    )
    for record in existing.scalars():
        record.revoked_at_utc = _utcnow()

    await db.commit()
    log.info("pin changed", profile_id=str(user.id))


# ---------------------------------------------------------------------------
# AJ3 (#411): one-time setup links. Public: whoever holds a working link is who it is for.
# ---------------------------------------------------------------------------


class SetupLinkRequest(BaseModel):
    """The token from the link's fragment. Any length up to 256 is looked up, so a mangled
    token gets the same refusal as a spent one rather than a validation error that tells
    them apart."""

    token: str = Field(min_length=1, max_length=256)


class SetupLinkCheckResponse(BaseModel):
    #: Whose account the link sets up, so the page can name them before asking for a PIN.
    displayName: str


class SetupLinkCompleteRequest(BaseModel):
    token: str = Field(min_length=1, max_length=256)
    #: The existing rules: 4 to 8 digits, and none from the weak list.
    pin: str

    @field_validator("pin")
    @classmethod
    def _check_pin(cls, value: str) -> str:
        return _validate_pin(value)


@router.post("/setup/check", response_model=SetupLinkCheckResponse)
async def check_setup_link(
    request: Request,
    payload: SetupLinkRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    limiter_db: Annotated[AsyncSession, Depends(get_limiter_db)],
) -> SetupLinkCheckResponse:
    """Whose account a link sets up, without spending it. A link that does not work, for
    whatever reason, gets one refusal. Every call is charged to the address's durable limit.
    """
    await enforce_durable_limit(
        request, limiter_db, f"setup:{client_address(request)}", SETUP_LINK_LIMIT
    )
    person = await whose_link(db, payload.token)
    if person is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=SETUP_LINK_REFUSAL)
    return SetupLinkCheckResponse(displayName=person.display_name)


@router.post("/setup/complete", response_model=TokenPair)
async def complete_setup(
    request: Request,
    payload: SetupLinkCompleteRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    limiter_db: Annotated[AsyncSession, Depends(get_limiter_db)],
) -> TokenPair:
    """Spend the link, set the person's PIN and sign them in, in one transaction.

    The link is spent by an update only a working link matches, so a second use, even one
    racing the first, is refused. The new session carries the person's current session
    version, which a reset raised, so nothing from before the reset works alongside it.
    """
    await enforce_durable_limit(
        request, limiter_db, f"setup:{client_address(request)}", SETUP_LINK_LIMIT
    )
    now = _utcnow()
    person = await use_link(db, payload.token, now)
    if person is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=SETUP_LINK_REFUSAL)
    person.pin_hash = hash_pin(payload.pin)
    person.failed_login_count = 0
    person.locked_until_utc = None
    person.last_login_at_utc = now
    record_action(
        db,
        user_id=person.id,
        action_type="update",
        target_table="profiles",
        target_id=person.id,
        changes={"pin": "chosen through a setup link"},
    )
    tokens = await _issue_tokens(db, person)
    log.info("setup link used", profile_id=str(person.id))
    return tokens
