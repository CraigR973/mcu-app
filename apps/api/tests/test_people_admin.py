"""AJ3 (#411): the People screen, one-time setup links, and signing a person out everywhere.

Everything goes through the real routes and real tokens: the admin signs in with a PIN, and a
new person's first session comes from their setup link. Sign-in limits and audit rows land in
the test's own transaction, which is rolled back afterwards.
"""

from __future__ import annotations

import itertools
import uuid
from collections.abc import AsyncIterator
from datetime import datetime, timedelta
from typing import Any

import jwt
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.auth import ACCESS_TTL, hash_pin, hash_token
from src.clock import utcnow
from src.database import get_db, get_limiter_db
from src.main import app
from src.models.admin_action import AdminAction
from src.models.notification import SUPPRESSED_PAUSED, NotificationCategory, PushSubscription
from src.models.profile import Profile, SetupLink, UserRole
from src.routers.people_admin import NAME_TAKEN, NEVER_AN_ADMIN
from src.services.notifications import active_subscriptions, queue_notification
from src.services.setup_links import SETUP_LINK_REFUSAL

ACCESS_SECRET = "test-access-secret-that-is-long-enough-32"
REFRESH_SECRET = "test-refresh-secret-that-is-different-32"
PIN = "4719"
NEW_PIN = "6283"
_addresses = itertools.count(1)


@pytest.fixture(autouse=True)
def _secrets(monkeypatch: pytest.MonkeyPatch) -> None:
    import src.auth as auth_module

    monkeypatch.setattr(auth_module.settings, "jwt_access_secret", ACCESS_SECRET)
    monkeypatch.setattr(auth_module.settings, "jwt_refresh_secret", REFRESH_SECRET)


@pytest_asyncio.fixture
async def api_session(db_conn: AsyncConnection) -> AsyncIterator[AsyncSession]:
    session = AsyncSession(
        bind=db_conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )
    try:
        yield session
    finally:
        await session.close()


@pytest_asyncio.fixture
async def client(api_session: AsyncSession) -> AsyncIterator[AsyncClient]:
    async def override_db() -> AsyncIterator[AsyncSession]:
        yield api_session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_limiter_db] = override_db
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
            yield http
    finally:
        app.dependency_overrides.clear()


def _name(stem: str) -> str:
    return f"AJ3 {stem} {uuid.uuid4().hex[:8]}"


async def _person(db: AsyncSession, role: UserRole, stem: str, *, pin: str | None = PIN) -> Profile:
    person = Profile(
        id=uuid.uuid4(),
        display_name=_name(stem),
        pin_hash=hash_pin(pin) if pin else None,
        role=role,
        keeps_shelves=False,
    )
    db.add(person)
    await db.flush()
    return person


@pytest_asyncio.fixture
async def craig(api_session: AsyncSession) -> Profile:
    return await _person(api_session, UserRole.admin, "Craig")


async def _sign_in(client: AsyncClient, person: Profile, pin: str = PIN) -> dict[str, str]:
    answer = await client.post(
        "/api/v1/auth/login",
        json={"displayName": person.display_name, "pin": pin},
        headers={"X-Forwarded-For": f"10.1.0.{next(_addresses) % 250}"},
    )
    assert answer.status_code == 200, answer.text
    body: dict[str, str] = answer.json()
    return body


def _bearer(tokens: dict[str, str]) -> dict[str, str]:
    return {"Authorization": f"Bearer {tokens['accessToken']}"}


@pytest_asyncio.fixture
async def admin(client: AsyncClient, craig: Profile) -> dict[str, str]:
    """Craig's headers, from a real sign-in."""
    return _bearer(await _sign_in(client, craig))


def _from_elsewhere() -> dict[str, str]:
    """A new address for each setup call, so the durable limit is tested on its own."""
    return {"X-Forwarded-For": f"10.2.{next(_addresses) % 250}.1"}


async def _check(client: AsyncClient, token: str) -> Any:
    return await client.post(
        "/api/v1/auth/setup/check", json={"token": token}, headers=_from_elsewhere()
    )


async def _complete(client: AsyncClient, token: str, pin: str = NEW_PIN) -> Any:
    return await client.post(
        "/api/v1/auth/setup/complete", json={"token": token, "pin": pin}, headers=_from_elsewhere()
    )


async def _add(
    client: AsyncClient, admin: dict[str, str], stem: str, access: str = "member"
) -> dict[str, Any]:
    answer = await client.post(
        "/api/v1/admin/people", json={"displayName": _name(stem), "access": access}, headers=admin
    )
    assert answer.status_code == 201, answer.text
    body: dict[str, Any] = answer.json()
    return body


async def _audit(db: AsyncSession, target: str) -> list[dict[str, Any]]:
    rows = await db.scalars(
        select(AdminAction)
        .where(AdminAction.target_id == target)
        .order_by(AdminAction.created_at.asc())
    )
    return [row.changes or {} for row in rows]


# ── A new person, from the admin's add to their first session ─────────────────


async def test_a_member_is_added_sets_a_pin_through_the_link_and_is_signed_in(
    client: AsyncClient, admin: dict[str, str], api_session: AsyncSession
) -> None:
    added = await _add(client, admin, "Alex")
    person, token = added["person"], added["setupToken"]
    assert (person["access"], person["state"], person["keepsShelves"]) == (
        "member",
        "waiting",
        False,
    )
    assert len(token) >= 43  # 256 random bits, URL-safe

    # Stored only as its digest: no row holds the token itself.
    links = list(
        await api_session.scalars(
            select(SetupLink).where(SetupLink.profile_id == uuid.UUID(person["id"]))
        )
    )
    assert [link.token_hash for link in links] == [hash_token(token)]
    assert links[0].expires_at_utc - links[0].created_at_utc == timedelta(hours=48)

    checked = await _check(client, token)
    assert checked.status_code == 200 and checked.json() == {"displayName": person["displayName"]}

    completed = await _complete(client, token)
    assert completed.status_code == 200, completed.text
    me = (await client.get("/api/v1/auth/me", headers=_bearer(completed.json()))).json()
    assert (me["role"], me["hasPin"], me["onboardingCompleted"]) == ("member", True, False)

    # Used once: a second use, or a look, is refused; the new PIN signs in.
    assert (await _complete(client, token)).json() == {"detail": SETUP_LINK_REFUSAL}
    assert (await _check(client, token)).json() == {"detail": SETUP_LINK_REFUSAL}
    signed = await client.post(
        "/api/v1/auth/login",
        json={"displayName": person["displayName"], "pin": NEW_PIN},
        headers=_from_elsewhere(),
    )
    assert signed.status_code == 200

    assert await _audit(api_session, person["id"]) == [
        {"displayName": person["displayName"], "access": "member"},
        {"setupLink": "issued"},
        {"pin": "chosen through a setup link"},
    ]


async def test_a_wrong_used_expired_or_revoked_link_gets_one_refusal(
    client: AsyncClient, admin: dict[str, str], api_session: AsyncSession
) -> None:
    refusal = (400, {"detail": SETUP_LINK_REFUSAL})

    async def outcome(token: str) -> list[tuple[int, Any]]:
        answers = [await _check(client, token), await _complete(client, token)]
        return [(answer.status_code, answer.json()) for answer in answers]

    assert await outcome("not-a-link") == [refusal, refusal]
    assert await outcome("x" * 256) == [refusal, refusal]

    used = (await _add(client, admin, "Used"))["setupToken"]
    assert (await _complete(client, used)).status_code == 200
    assert await outcome(used) == [refusal, refusal]

    expired = await _add(client, admin, "Expired")
    await api_session.execute(
        update(SetupLink)
        .where(SetupLink.profile_id == uuid.UUID(expired["person"]["id"]))
        .values(expires_at_utc=utcnow() - timedelta(seconds=1))
    )
    assert await outcome(expired["setupToken"]) == [refusal, refusal]

    # A new link revokes the last, and only the new one works.
    first = await _add(client, admin, "Revoked")
    again = await client.post(f"/api/v1/admin/people/{first['person']['id']}/reset", headers=admin)
    assert again.status_code == 200, again.text
    assert await outcome(first["setupToken"]) == [refusal, refusal]
    live = await api_session.scalars(
        select(SetupLink).where(
            SetupLink.profile_id == uuid.UUID(first["person"]["id"]),
            SetupLink.used_at_utc.is_(None),
            SetupLink.revoked_at_utc.is_(None),
        )
    )
    assert len(list(live)) == 1
    assert (await _check(client, again.json()["setupToken"])).status_code == 200

    # A paused person's link is revoked, and refused the same way.
    paused = await _add(client, admin, "Paused")
    pause = await client.post(f"/api/v1/admin/people/{paused['person']['id']}/pause", headers=admin)
    assert pause.status_code == 200
    assert await outcome(paused["setupToken"]) == [refusal, refusal]


async def test_a_weak_or_badly_formed_pin_is_refused_and_leaves_the_link_working(
    client: AsyncClient, admin: dict[str, str]
) -> None:
    token = (await _add(client, admin, "Weak"))["setupToken"]
    for pin in ("1234", "12", "123456789", "12ab"):
        assert (await _complete(client, token, pin)).status_code == 422
    assert (await _complete(client, token, NEW_PIN)).status_code == 200


async def test_the_setup_calls_carry_the_durable_limit_by_address(
    client: AsyncClient, admin: dict[str, str]
) -> None:
    token = (await _add(client, admin, "Limited"))["setupToken"]
    same_place = {"X-Forwarded-For": "10.9.9.9"}
    answers = [
        (
            await client.post("/api/v1/auth/setup/check", json={"token": token}, headers=same_place)
        ).status_code
        for _ in range(11)
    ]
    assert answers == [200] * 10 + [429]
    # Another address is untouched.
    assert (await _check(client, token)).status_code == 200


# ── What the People screen may and may not do ────────────────────────────────


async def test_the_list_shows_everyone_with_access_state_and_last_sign_in(
    client: AsyncClient, admin: dict[str, str], craig: Profile, api_session: AsyncSession
) -> None:
    mark = await _person(api_session, UserRole.viewer, "Mark")
    paused = await _person(api_session, UserRole.member, "Paused")
    paused.is_active = False
    await api_session.flush()
    waiting = (await _add(client, admin, "Waiting"))["person"]

    listed = (await client.get("/api/v1/admin/people", headers=admin)).json()
    rows = {row["id"]: row for row in listed["items"]}
    assert listed["houseMaximum"] == {"dailyMessageCap": 200, "dailyCostCapUsd": "10.00"}

    me = rows[str(craig.id)]
    assert (me["access"], me["state"], me["isYou"]) == ("admin", "active", True)
    assert me["lastSignInUtc"] is not None
    assert (rows[str(mark.id)]["access"], rows[str(mark.id)]["state"]) == ("full", "active")
    assert rows[str(mark.id)]["assistantLimits"] is None  # full access sets their own
    assert rows[str(paused.id)]["state"] == "paused"
    row = rows[waiting["id"]]
    assert (row["state"], row["access"]) == ("waiting", "member")
    assert row["setupLinkExpiresUtc"] is not None
    assert row["assistantLimits"] == {"dailyMessageCap": 50, "dailyCostCapUsd": "2.00"}
    # The link itself is shown once, when issued, and never in the list.
    assert "setupToken" not in str(listed)


async def test_the_list_names_a_person_whose_diary_read_nothing_never_their_username(
    client: AsyncClient, admin: dict[str, str], api_session: AsyncSession
) -> None:
    """AS5 (UX62-05): a member's diary read nothing and only asking found it out. The row says
    when; the username stays theirs. A cleared username takes the line with it."""
    empty = await _person(api_session, UserRole.member, "Empty")
    empty.letterboxd_username = "an_empty_diary"
    empty.letterboxd_read_nothing_utc = datetime(2026, 12, 19, 16, 2)
    reads = await _person(api_session, UserRole.member, "Reads")
    reads.letterboxd_username = "a_full_diary"
    cleared = await _person(api_session, UserRole.member, "Cleared")
    cleared.letterboxd_read_nothing_utc = datetime(2026, 12, 19, 16, 2)
    await api_session.flush()

    listed = (await client.get("/api/v1/admin/people", headers=admin)).json()
    rows = {row["id"]: row for row in listed["items"]}

    assert rows[str(empty.id)]["letterboxdReadNothingUtc"].startswith("2026-12-19T16:02:00")
    assert rows[str(reads.id)]["letterboxdReadNothingUtc"] is None
    assert rows[str(cleared.id)]["letterboxdReadNothingUtc"] is None
    assert "an_empty_diary" not in str(listed)


async def test_the_people_screen_never_changes_an_admin_nor_the_admin_using_it(
    client: AsyncClient, admin: dict[str, str], craig: Profile, api_session: AsyncSession
) -> None:
    other_admin = await _person(api_session, UserRole.admin, "Second admin")
    for target in (craig, other_admin):
        for method, path, body in (
            ("PATCH", "", {"access": "member"}),
            ("POST", "/pause", None),
            ("POST", "/resume", None),
            ("POST", "/reset", None),
            ("PUT", "/assistant-limits", {"dailyMessageCap": 1}),
        ):
            answer = await client.request(
                method, f"/api/v1/admin/people/{target.id}{path}", json=body, headers=admin
            )
            assert (answer.status_code, answer.json()) == (403, {"detail": NEVER_AN_ADMIN})
    # Nor is anyone added as an admin.
    made = await client.post(
        "/api/v1/admin/people",
        json={"displayName": _name("Boss"), "access": "admin"},
        headers=admin,
    )
    assert made.status_code == 422


async def test_nobody_but_the_admin_reaches_the_people_screen(
    client: AsyncClient, api_session: AsyncSession
) -> None:
    mark = await _person(api_session, UserRole.viewer, "Mark")
    headers = _bearer(await _sign_in(client, mark))
    assert (await client.get("/api/v1/admin/people", headers=headers)).status_code == 403
    assert (
        await client.post(
            "/api/v1/admin/people",
            json={"displayName": _name("Sneaky"), "access": "full"},
            headers=headers,
        )
    ).status_code == 403


async def test_display_names_stay_unique_however_they_are_written(
    client: AsyncClient, admin: dict[str, str]
) -> None:
    stem = f"Alex {uuid.uuid4().hex[:6]}"
    first = await client.post(
        "/api/v1/admin/people",
        json={"displayName": f"  {stem}  ", "access": "member"},
        headers=admin,
    )
    assert first.status_code == 201
    assert first.json()["person"]["displayName"] == stem  # stored tidy

    fullwidth = "".join(chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in stem)
    accented = stem.replace("A", "Á", 1).replace("e", "é", 1)
    spellings = (stem.upper(), stem.replace(" ", "   "), f"\t{stem.lower()}\n", fullwidth, accented)
    for spelling in spellings:
        again = await client.post(
            "/api/v1/admin/people", json={"displayName": spelling, "access": "full"}, headers=admin
        )
        assert (again.status_code, again.json()) == (409, {"detail": NAME_TAKEN}), spelling
    hidden = await client.post(
        "/api/v1/admin/people",
        json={"displayName": stem[:2] + "​" + stem[2:], "access": "full"},
        headers=admin,
    )
    assert hidden.status_code == 422


async def test_access_and_keeping_the_shelves_change_and_are_audited(
    client: AsyncClient, admin: dict[str, str], api_session: AsyncSession
) -> None:
    person = (await _add(client, admin, "Robin"))["person"]
    path = f"/api/v1/admin/people/{person['id']}"

    shelves_for_a_member = await client.patch(path, json={"keepsShelves": True}, headers=admin)
    assert shelves_for_a_member.status_code == 422

    full = (await client.patch(path, json={"access": "full"}, headers=admin)).json()
    assert (full["access"], full["assistantLimits"]) == ("full", None)
    keeps = (await client.patch(path, json={"keepsShelves": True}, headers=admin)).json()
    assert keeps["keepsShelves"] is True

    # A member keeps no shelves, so making Robin a member switches it off.
    member = (await client.patch(path, json={"access": "member"}, headers=admin)).json()
    assert (member["access"], member["keepsShelves"]) == ("member", False)
    stored = await api_session.get(Profile, uuid.UUID(person["id"]))
    assert stored is not None and (stored.role, stored.keeps_shelves) == (UserRole.member, False)

    assert (await _audit(api_session, person["id"]))[2:] == [
        {"access": {"from": "member", "to": "full"}},
        {"keepsShelves": {"from": False, "to": True}},
        {"access": {"from": "full", "to": "member"}, "keepsShelves": {"from": True, "to": False}},
    ]


async def test_a_members_assistant_limits_are_set_within_the_house_maximum(
    client: AsyncClient, admin: dict[str, str], api_session: AsyncSession
) -> None:
    member = (await _add(client, admin, "Sky"))["person"]
    full = (await _add(client, admin, "Lee", access="full"))["person"]
    path = f"/api/v1/admin/people/{member['id']}/assistant-limits"

    set_ = await client.put(
        path, json={"dailyMessageCap": 20, "dailyCostCapUsd": "1.50"}, headers=admin
    )
    assert set_.json()["assistantLimits"] == {"dailyMessageCap": 20, "dailyCostCapUsd": "1.50"}
    for over in ({"dailyMessageCap": 201}, {"dailyCostCapUsd": "10.01"}, {"dailyCostCapUsd": "0"}):
        assert (await client.put(path, json=over, headers=admin)).status_code == 422
    theirs = await client.put(
        f"/api/v1/admin/people/{full['id']}/assistant-limits",
        json={"dailyMessageCap": 5},
        headers=admin,
    )
    assert theirs.status_code == 422

    audited = await api_session.scalars(
        select(AdminAction).where(AdminAction.target_table == "ai_settings")
    )
    assert [
        row.changes for row in audited if (row.changes or {}).get("person") == member["id"]
    ] == [
        {
            "person": member["id"],
            "dailyMessageCap": {"from": 50, "to": 20},
            "dailyCostCapUsd": {"from": "2.00", "to": "1.50"},
        }
    ]


# ── Pause, resume and reset ──────────────────────────────────────────────────


async def test_a_pause_signs_the_person_out_at_their_next_request_and_sends_them_nothing(
    client: AsyncClient, admin: dict[str, str], api_session: AsyncSession
) -> None:
    pat = await _person(api_session, UserRole.viewer, "Pat")
    tokens = await _sign_in(client, pat)
    assert (await client.get("/api/v1/auth/me", headers=_bearer(tokens))).status_code == 200
    api_session.add(
        PushSubscription(
            id=uuid.uuid4(),
            user_id=pat.id,
            endpoint=f"https://push.example/{uuid.uuid4()}",
            p256dh="k" * 87,
            auth="a" * 22,
        )
    )
    await api_session.flush()
    assert len(await active_subscriptions(api_session, pat.id)) == 1

    paused = await client.post(f"/api/v1/admin/people/{pat.id}/pause", headers=admin)
    assert paused.json()["state"] == "paused"

    assert (await client.get("/api/v1/auth/me", headers=_bearer(tokens))).status_code == 401
    renewed = await client.post(
        "/api/v1/auth/refresh", json={"refreshToken": tokens["refreshToken"]}
    )
    assert renewed.status_code == 401
    refused = await client.post(
        "/api/v1/auth/login",
        json={"displayName": pat.display_name, "pin": PIN},
        headers=_from_elsewhere(),
    )
    assert refused.status_code == 401

    # Sent nothing: a push is written suppressed, and no device is chosen for one queued earlier.
    pushed = await queue_notification(
        api_session,
        user_id=pat.id,
        category=NotificationCategory.movie_night,
        title="A night",
        body="Come and pick",
    )
    assert pushed is not None and pushed.suppressed_reason == SUPPRESSED_PAUSED
    assert await active_subscriptions(api_session, pat.id) == []

    # Resumed: the PIN works again, but nothing from before the pause does.
    resumed = await client.post(f"/api/v1/admin/people/{pat.id}/resume", headers=admin)
    assert resumed.json()["state"] == "active"
    assert (await client.get("/api/v1/auth/me", headers=_bearer(tokens))).status_code == 401
    assert (
        await client.get("/api/v1/auth/me", headers=_bearer(await _sign_in(client, pat)))
    ).status_code == 200
    assert await _audit(api_session, str(pat.id)) == [
        {"state": {"from": "active", "to": "paused"}},
        {"state": {"from": "paused", "to": "active"}},
    ]


async def test_a_reset_clears_the_pin_signs_out_everywhere_and_issues_a_link(
    client: AsyncClient, admin: dict[str, str], api_session: AsyncSession
) -> None:
    jo = await _person(api_session, UserRole.member, "Jo")
    phone, laptop = await _sign_in(client, jo), await _sign_in(client, jo)

    reset = await client.post(f"/api/v1/admin/people/{jo.id}/reset", headers=admin)
    assert reset.status_code == 200
    assert reset.json()["person"]["state"] == "waiting"

    for tokens in (phone, laptop):
        assert (await client.get("/api/v1/auth/me", headers=_bearer(tokens))).status_code == 401
        renewed = await client.post(
            "/api/v1/auth/refresh", json={"refreshToken": tokens["refreshToken"]}
        )
        assert renewed.status_code == 401
    # The hazard a reset must close: a PIN-less account sets its first PIN with only a token.
    # A token from before the reset no longer reaches that route.
    hijack = await client.post("/api/v1/auth/pin", json={"newPin": "9157"}, headers=_bearer(phone))
    assert hijack.status_code == 401
    old_pin = await client.post(
        "/api/v1/auth/login",
        json={"displayName": jo.display_name, "pin": PIN},
        headers=_from_elsewhere(),
    )
    assert old_pin.status_code != 200

    fresh = await _complete(client, reset.json()["setupToken"])
    assert fresh.status_code == 200
    assert (await client.get("/api/v1/auth/me", headers=_bearer(fresh.json()))).status_code == 200
    assert await _audit(api_session, str(jo.id)) == [
        {"setupLink": "issued", "pin": "reset"},
        {"pin": "chosen through a setup link"},
    ]


async def test_a_paused_person_is_resumed_before_a_reset(
    client: AsyncClient, admin: dict[str, str], api_session: AsyncSession
) -> None:
    kim = await _person(api_session, UserRole.member, "Kim")
    await client.post(f"/api/v1/admin/people/{kim.id}/pause", headers=admin)
    assert (
        await client.post(f"/api/v1/admin/people/{kim.id}/reset", headers=admin)
    ).status_code == 409


async def test_a_token_from_before_session_versions_still_works_until_a_version_is_raised(
    client: AsyncClient, api_session: AsyncSession
) -> None:
    """Tokens issued before migration 086 carry no version: they count as 0, as every
    profile starts, so the deploy signs nobody out."""
    ash = await _person(api_session, UserRole.viewer, "Ash")
    now = utcnow()
    legacy = jwt.encode(
        {"sub": str(ash.id), "role": "viewer", "exp": now + ACCESS_TTL, "iat": now},
        ACCESS_SECRET,
        algorithm="HS256",
    )
    headers = {"Authorization": f"Bearer {legacy}"}
    assert (await client.get("/api/v1/auth/me", headers=headers)).status_code == 200
    ash.session_version += 1
    await api_session.flush()
    assert (await client.get("/api/v1/auth/me", headers=headers)).status_code == 401
