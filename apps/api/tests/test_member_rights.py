"""AJ1 (#411): every write route's gate, a member's rights, and Mark's, unchanged.

**Every write route names one of three gates:** the admin (`AdminUser`), full access
(`FullAccessUser`: the admin and Mark's role, `viewer`), or anyone signed in (`SignedInUser`);
four need no sign-in, each listed with its reason. A write that names none fails here, so a new
route is given its gate on purpose and never left open to members by default. The two lists
below are the decision (#411): moving a route between them is recorded in `DECISIONS.md` first,
never a quiet edit here.

Refusals are proved without a database, as `test_admin_routes.py` proves the admin's: a gate
refuses before the handler runs, so the session each route is handed is a stand-in that nothing
should touch.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import AsyncIterator, Callable
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from fastapi import HTTPException
from fastapi.routing import APIRoute, iter_route_contexts
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import (
    MEMBER_REFUSAL,
    get_current_user,
    require_admin,
    require_full_access,
    require_signed_in,
)
from src.database import get_db
from src.main import app
from src.models.profile import Profile, UserRole
from src.services import assigned_reviews as reviews
from src.services.ai.tools import execute_tool, prepare_write, tools_for
from src.services.audiences import keeps_the_shelves, puts_discs_back, shelf_keepers
from tests.test_admin_routes import ADMIN_ROUTES
from tests.test_needs_you_api import api_session as api_session

_WRITES = {"POST", "PUT", "PATCH", "DELETE"}
_BODY_METHODS = {"POST", "PUT", "PATCH"}

#: The writes that need no sign-in, and why.
PUBLIC_WRITES = {
    ("POST", "/api/v1/auth/login"): "signing in is how a person gets a token",
    ("POST", "/api/v1/auth/refresh"): "the refresh token in the body is the credential",
    ("POST", "/api/v1/auth/logout"): "it revokes the refresh token in the body",
    ("POST", "/api/v1/ebay/account-deletion"): "eBay's notice, proved by its own signature",
    # AJ3 (#411): the setup link in the body is the credential, charged to the address's
    # durable limit.
    ("POST", "/api/v1/auth/setup/check"): "the setup link in the body is the credential",
    ("POST", "/api/v1/auth/setup/complete"): "the setup link in the body is the credential",
}

#: Full access: the admin and Mark, never a member (#411). Discs, wants, lending, eBay,
#: identity, completion exclusions and the assistant's limits.
FULL_ACCESS_WRITES = frozenset(
    {
        ("PUT", "/api/v1/ai/settings"),
        ("POST", "/api/v1/barcode/lookup"),
        ("POST", "/api/v1/barcode/confirm"),
        ("POST", "/api/v1/collection"),
        ("PUT", "/api/v1/collection/{item_id}"),
        ("POST", "/api/v1/collection/{item_id}/edition/confirm"),
        ("POST", "/api/v1/collection/move"),
        ("PUT", "/api/v1/collection/{item_id}/listing"),
        ("DELETE", "/api/v1/collection/{item_id}"),
        ("POST", "/api/v1/ebay/price-estimate"),
        ("POST", "/api/v1/ebay/listing-url"),
        ("POST", "/api/v1/ebay/account/connect"),
        ("POST", "/api/v1/ebay/account/complete"),
        ("DELETE", "/api/v1/ebay/account"),
        ("POST", "/api/v1/ebay/targets/listing"),
        ("POST", "/api/v1/ebay/targets/search"),
        ("PATCH", "/api/v1/ebay/targets/{target_id}"),
        ("DELETE", "/api/v1/ebay/targets/{target_id}"),
        ("POST", "/api/v1/identify/doubts/{doubt_id}/keep"),
        ("POST", "/api/v1/identify/copies/{item_id}/move"),
        ("POST", "/api/v1/insights/completion/{set_id}/exclusions"),
        ("DELETE", "/api/v1/insights/completion/{set_id}/exclusions/{tmdb_id}"),
        ("POST", "/api/v1/movies/{movie_id}/identify"),
        ("PUT", "/api/v1/loans/{loan_id}/return"),
        ("PATCH", "/api/v1/loans/{loan_id}"),
        ("POST", "/api/v1/wanted"),
        ("PUT", "/api/v1/wanted/{item_id}"),
        ("DELETE", "/api/v1/wanted/{item_id}"),
    }
)

#: Anyone signed in, a member included (#411): their own PIN and wizard, the assistant's chats,
#: their own questions, Tell Craig, their calendar feed, every cinema trip and movie night call,
#: Feeling lucky, their devices and alerts, their photo, their smart collections, their
#: Letterboxd name and sync, their watch log, and asking to borrow a disc for themselves.
SIGNED_IN_WRITES = frozenset(
    {
        ("POST", "/api/v1/ai/ask"),
        ("POST", "/api/v1/ai/conversations"),
        ("DELETE", "/api/v1/ai/conversations/{conversation_id}"),
        ("POST", "/api/v1/ai/conversations/{conversation_id}/messages"),
        ("POST", "/api/v1/ai/tool-calls/{call_id}/resolve"),
        ("POST", "/api/v1/needs-you/reviews/{review_id}/answer"),
        ("POST", "/api/v1/attention/notes"),
        ("POST", "/api/v1/auth/onboarding/complete"),
        ("POST", "/api/v1/auth/pin"),
        ("POST", "/api/v1/calendar/subscribe"),
        ("POST", "/api/v1/cinema-trips"),
        ("PUT", "/api/v1/cinema-trips/{trip_id}/reply"),
        ("POST", "/api/v1/cinema-trips/{trip_id}/move"),
        ("POST", "/api/v1/cinema-trips/{trip_id}/keep"),
        ("POST", "/api/v1/cinema-trips/{trip_id}/invitees"),
        ("POST", "/api/v1/cinema-trips/{trip_id}/cancel"),
        # AN1 (#430): saying tickets are booked, and taking it back.
        ("POST", "/api/v1/cinema-trips/{trip_id}/tickets"),
        ("POST", "/api/v1/cinema-trips/{trip_id}/tickets/undo"),
        ("POST", "/api/v1/feeling-lucky"),
        ("POST", "/api/v1/movie-list"),
        ("PUT", "/api/v1/movie-list/{film_id}/upvote"),
        # AU2 (#475): off a watchlist, a past night copied, and watchlists themselves.
        ("DELETE", "/api/v1/movie-list/{film_id}"),
        ("POST", "/api/v1/movie-night/{session_id}/copy"),
        ("POST", "/api/v1/watchlists"),
        ("PATCH", "/api/v1/watchlists/{watchlist_id}"),
        ("DELETE", "/api/v1/watchlists/{watchlist_id}"),
        # AV2 (#479): anybody can leave one.
        ("POST", "/api/v1/watchlists/{watchlist_id}/leave"),
        ("POST", "/api/v1/movie-night"),
        ("POST", "/api/v1/movie-night/join/{invite_token}"),
        ("POST", "/api/v1/movie-night/{session_id}/end"),
        ("POST", "/api/v1/movie-night/{session_id}/send"),
        ("POST", "/api/v1/movie-night/{session_id}/cant-make-it"),
        ("POST", "/api/v1/movie-night/{session_id}/settle"),
        ("POST", "/api/v1/movie-night/{session_id}/move"),
        ("POST", "/api/v1/notifications/subscriptions/status"),
        ("POST", "/api/v1/notifications/subscriptions"),
        ("DELETE", "/api/v1/notifications/subscriptions/{subscription_id}"),
        ("POST", "/api/v1/notifications/subscriptions/{subscription_id}/test"),
        ("PUT", "/api/v1/notifications/preferences"),
        ("PUT", "/api/v1/profile-photos/me"),
        ("DELETE", "/api/v1/profile-photos/me"),
        ("POST", "/api/v1/smart-collections"),
        ("PUT", "/api/v1/smart-collections/{collection_id}"),
        ("DELETE", "/api/v1/smart-collections/{collection_id}"),
        ("POST", "/api/v1/loans"),
        ("PUT", "/api/v1/watch-history/username"),
        ("POST", "/api/v1/watch-history/sync"),
        # AJ4 (#417): a person brings in their own Letterboxd export, members included.
        ("POST", "/api/v1/watch-history/import"),
        ("POST", "/api/v1/watch-history/import/confirm"),
        ("DELETE", "/api/v1/watch-history/import"),
        ("POST", "/api/v1/watch-log"),
        # AL5 (#422): stars for their own viewing, the morning after.
        ("PATCH", "/api/v1/watch-log/{entry_id}"),
        ("DELETE", "/api/v1/watch-log/{entry_id}"),
    }
)

_GATES: dict[Callable[..., Any], str] = {
    require_admin: "admin",
    require_full_access: "full",
    require_signed_in: "signed_in",
}


def _gates(dependant: Any) -> set[str]:
    found: set[str] = set()
    for dep in dependant.dependencies:
        if dep.call in _GATES:
            found.add(_GATES[dep.call])
        found |= _gates(dep)
    return found


def write_routes() -> dict[tuple[str, str], set[str]]:
    """Each write (method, path) and the gates it names, at any depth."""
    found: dict[tuple[str, str], set[str]] = {}
    for context in iter_route_contexts(app.routes):
        route = context.original_route
        if not isinstance(route, APIRoute):
            continue
        dependant = getattr(context, "dependant", None) or route.dependant
        for method in context.methods or route.methods:
            if method in _WRITES:
                found[(method, context.path)] = _gates(dependant)
    return found


def _person(role: UserRole, name: str = "Someone") -> Profile:
    return Profile(id=uuid.uuid4(), display_name=name, pin_hash=None, role=role)


def test_every_write_route_names_exactly_one_gate() -> None:
    routes = write_routes()
    unnamed = sorted(key for key, gates in routes.items() if not gates and key not in PUBLIC_WRITES)
    several = sorted(key for key, gates in routes.items() if len(gates) > 1)
    assert unnamed == [], (
        f"name a gate on these writes (AdminUser, FullAccessUser, SignedInUser): {unnamed}"
    )
    assert several == [], f"these writes name more than one gate: {several}"
    for key in PUBLIC_WRITES:
        assert routes.get(key) == set(), f"{key} is listed as needing no sign-in"


def test_the_member_gates_are_exactly_the_pinned_ones() -> None:
    routes = write_routes()
    full = {key for key, gates in routes.items() if gates == {"full"}}
    signed_in = {key for key, gates in routes.items() if gates == {"signed_in"}}
    assert full == FULL_ACCESS_WRITES, (
        f"left full access: {sorted(FULL_ACCESS_WRITES - full)}; "
        f"new: {sorted(full - FULL_ACCESS_WRITES)}"
    )
    assert signed_in == SIGNED_IN_WRITES, (
        f"left members: {sorted(SIGNED_IN_WRITES - signed_in)}; "
        f"opened to members: {sorted(signed_in - SIGNED_IN_WRITES)}"
    )
    # AJ4 (#417) opened its 3 import calls, AL4 (#422) a night's 3 answers, AN1 (#430) a
    # trip's 2 ticket calls. AT1 (#474) removed "Did you watch it?", a night's and a trip's.
    # AT2: a night's picking, adding and finishing became the list's adding and upvoting.
    # AU2: a film off a watchlist, a night copied, and a watchlist made, changed and deleted.
    # AV2 (#479): and left.
    assert (len(full), len(signed_in)) == (28, 53)


async def test_mark_keeps_every_write_he_had() -> None:
    """Mark's rights, route by route: each of the 67 writes open to him before AJ1 still names
    a gate that lets a viewer through, and the admin's are still the admin's."""
    mark = _person(UserRole.viewer, "Mark")
    routes = write_routes()
    for key in sorted(FULL_ACCESS_WRITES | SIGNED_IN_WRITES):
        (gate,) = routes[key]
        call = require_full_access if gate == "full" else require_signed_in
        assert await call(mark) is mark, key
    with pytest.raises(HTTPException):
        await require_admin(mark)
    assert {key for key, gates in routes.items() if gates == {"admin"}} <= ADMIN_ROUTES


async def _refusals(member: Profile, requests: list[tuple[str, str, Any]]) -> list[str]:
    async def as_member() -> Profile:
        return member

    async def stand_in_session() -> AsyncIterator[object]:
        yield object()

    app.dependency_overrides[get_current_user] = as_member
    app.dependency_overrides[get_db] = stand_in_session
    let_through: list[str] = []
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            for method, path, body in requests:
                url = re.sub(r"\{[^}]+\}", str(uuid.UUID(int=1)), path)
                response = await client.request(method, url, json=body)
                if response.status_code != 403:
                    let_through.append(f"{method} {path}: {response.status_code}")
                elif path in {p for _m, p in FULL_ACCESS_WRITES} and "full access" not in (
                    response.json().get("detail", "")
                ):
                    let_through.append(f"{method} {path}: refused without the plain sentence")
    finally:
        app.dependency_overrides.clear()
    return let_through


async def test_a_member_is_refused_at_every_full_access_and_admin_write() -> None:
    member = _person(UserRole.member)
    requests = [
        (method, path, {} if method in _BODY_METHODS else None)
        for method, path in sorted(FULL_ACCESS_WRITES | ADMIN_ROUTES)
    ]
    assert await _refusals(member, requests) == []


async def test_the_refusal_is_one_plain_sentence() -> None:
    with pytest.raises(HTTPException) as refused:
        await require_full_access(_person(UserRole.member))
    assert refused.value.status_code == 403
    assert refused.value.detail == MEMBER_REFUSAL
    assert MEMBER_REFUSAL.endswith(".") and "\n" not in MEMBER_REFUSAL


async def test_a_member_asks_to_borrow_but_never_lends() -> None:
    member = _person(UserRole.member)
    lend = {"collectionItemId": str(uuid.uuid4()), "borrowerName": "A friend", "state": "out"}
    assert await _refusals(member, [("POST", "/api/v1/loans", lend)]) == []


def test_the_assistant_offers_a_member_no_want_writes() -> None:
    names = {role: {tool["name"] for tool in tools_for(role)} for role in UserRole}
    assert "add_to_wanted" not in names[UserRole.member]
    assert "log_watch" in names[UserRole.member]
    assert {"add_to_wanted", "log_watch"} <= names[UserRole.viewer]
    assert names[UserRole.viewer] == names[UserRole.admin]
    assert names[UserRole.member] == names[UserRole.viewer] - {"add_to_wanted"}


async def test_the_assistant_refuses_a_member_s_want_write_however_it_arrives() -> None:
    """A tool list is a hint, not a boundary: a call the model invents is refused when the card
    is prepared and again when it would run."""
    member = _person(UserRole.member)
    stand_in: Any = object()
    proposal = await prepare_write(
        "add_to_wanted", {"title": "Heat"}, user=member, db=stand_in, today=date(2026, 12, 15)
    )
    assert proposal.refusal is not None and "member" in proposal.refusal
    outcome = await execute_tool("add_to_wanted", {"title": "Heat"}, user=member, db=stand_in)
    assert not outcome.ok and "member" in outcome.text


def test_mark_s_id_lives_only_in_the_migration_and_the_test_fixtures() -> None:
    """#306 bound Mark's jobs to his id; AJ1 (#411) put them on a stored flag. The id may stay
    in migration 085, which sets that flag once, and in tests; nowhere the app runs."""
    root = Path(__file__).resolve().parents[3]
    needle = "-".join(("d900b8bc", "a46c", "4691", "9c16", "cde3b4d72cd5"))
    allowed = {root / "apps/api/migrations/versions/085_member_role.py"}
    roots = [
        root / "apps/api/src",
        root / "apps/api/migrations",
        root / "apps/web/src",
        root / "packages/shared/src",
        root / "apps/e2e",
    ]
    skip = {"node_modules", "__pycache__", "dist", "test-results", "playwright-report", ".cache"}
    found = []
    for base in roots:
        for path in base.rglob("*"):
            if not path.is_file() or skip & set(path.parts) or path in allowed:
                continue
            if path.suffix not in {".py", ".ts", ".tsx", ".js", ".json", ".sql"}:
                continue
            if needle in path.read_text(errors="ignore"):
                found.append(str(path.relative_to(root)))
    assert found == []


def test_who_keeps_the_shelves_is_the_admins_and_the_flag() -> None:
    craig = _person(UserRole.admin, "Craig")
    mark = _person(UserRole.viewer, "Mark")
    mark.keeps_shelves = True
    other = _person(UserRole.viewer, "Someone with full access")
    other.keeps_shelves = False
    member = _person(UserRole.member, "A member")
    member.keeps_shelves = False
    assert [keeps_the_shelves(p) for p in (craig, mark, other, member)] == [
        True,
        True,
        False,
        False,
    ]
    assert puts_discs_back([craig, mark]) is mark
    assert puts_discs_back([craig]) is None


async def _profile(db: AsyncSession, role: UserRole, name: str, **values: Any) -> Profile:
    person = Profile(
        id=uuid.uuid4(),
        display_name=f"AJ1 {name} {uuid.uuid4().hex[:8]}",
        pin_hash=None,
        role=role,
        **values,
    )
    db.add(person)
    await db.flush()
    return person


async def test_no_member_keeps_the_shelves(api_session: AsyncSession) -> None:
    member = await _profile(api_session, UserRole.member, "Member")
    member.keeps_shelves = True
    with pytest.raises(IntegrityError, match="ck_profiles_member_keeps_no_shelves"):
        async with api_session.begin_nested():
            await api_session.flush()


async def test_the_shelf_keepers_are_read_from_the_flag(api_session: AsyncSession) -> None:
    craig = await _profile(api_session, UserRole.admin, "Craig")
    mark = await _profile(api_session, UserRole.viewer, "Mark", keeps_shelves=True)
    other = await _profile(api_session, UserRole.viewer, "Other")
    member = await _profile(api_session, UserRole.member, "Member")
    keepers = {p.id for p in await shelf_keepers(api_session)}
    assert {craig.id, mark.id} <= keepers
    assert not {other.id, member.id} & keepers


async def test_questions_go_to_the_keeper_who_is_not_an_admin_else_the_admin(
    api_session: AsyncSession,
) -> None:
    await _profile(api_session, UserRole.admin, "Craig")
    mark = await _profile(api_session, UserRole.viewer, "Mark", keeps_shelves=True)
    await _profile(api_session, UserRole.member, "Member")
    assert (await reviews.question_keeper(api_session)).id == mark.id
    mark.is_active = False
    await api_session.flush()
    fallback = await reviews.question_keeper(api_session)
    assert fallback.role is UserRole.admin


async def test_a_question_is_never_assigned_to_a_member(api_session: AsyncSession) -> None:
    member = await _profile(api_session, UserRole.member, "Member")
    mark = await _profile(api_session, UserRole.viewer, "Mark", keeps_shelves=True)
    with pytest.raises(HTTPException) as refused:
        await reviews.active_person(api_session, member.id)
    assert refused.value.status_code == 422
    assert (await reviews.active_person(api_session, mark.id)).id == mark.id
