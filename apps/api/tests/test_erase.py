"""AS6 (PV59-03): "Remove and erase" — the dry run per table, and one audited transaction.

A seeded person who leaves holds a little of everything: watches, a diary question and a
collection question (the ``RESTRICT`` key), an assistant conversation, a cinema trip they
proposed with someone else's invitation on it, an invitation to someone else's trip, a closed
loan, a note to the admin, a daily-check row about them, a copy they added, and the audit
entries that name them. Someone who stays holds the same kinds of row, and keeps them all.

Every test runs in a rolled-back transaction on a real Postgres (CI's; on the Mac a throwaway
one). Nothing here touches live data.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import Text, func, select, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.auth import get_current_user
from src.database import get_db
from src.main import app
from src.models.admin_action import AdminAction
from src.models.ai import AiConversation, AiMessage
from src.models.assigned_review import AssignedReview
from src.models.cinema_trip import CinemaTrip, CinemaTripInvitee
from src.models.collection_item import CollectionItem
from src.models.craig_note import CraigNote
from src.models.health import HealthCheck
from src.models.loan import LOANS_TABLE, Loan
from src.models.movie import Movie
from src.models.notification import Notification
from src.models.profile import Profile, UserRole
from src.models.watch_log import WatchLog
from src.routers.people_admin import NEVER_AN_ADMIN
from src.services import erase as service

NOW = datetime(2026, 12, 25, 12, 0)


@pytest_asyncio.fixture
async def api_session(db_conn: AsyncConnection) -> AsyncIterator[AsyncSession]:
    session = AsyncSession(
        bind=db_conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )
    try:
        yield session
    finally:
        await session.close()


async def _person(db: AsyncSession, stem: str, role: UserRole, *, active: bool = True) -> Profile:
    person = Profile(
        id=uuid.uuid4(),
        display_name=f"AS6 {stem} {uuid.uuid4().hex[:6]}",
        role=role,
        is_active=active,
        keeps_shelves=False,
    )
    db.add(person)
    await db.flush()
    return person


@pytest_asyncio.fixture
async def admin(api_session: AsyncSession) -> Profile:
    return await _person(api_session, "Admin", UserRole.admin)


@pytest_asyncio.fixture
async def client(api_session: AsyncSession, admin: Profile) -> AsyncIterator[AsyncClient]:
    async def override_db() -> AsyncIterator[AsyncSession]:
        yield api_session

    async def override_user() -> Profile:
        return admin

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = override_user
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
            yield http
    finally:
        app.dependency_overrides.clear()


@dataclass
class Held:
    """What one seeded person holds, by id."""

    person: Profile
    trip: uuid.UUID
    diary_question: uuid.UUID
    collection_question: uuid.UUID
    loan: uuid.UUID
    copy: uuid.UUID


async def _film(db: AsyncSession, title: str) -> Movie:
    movie = Movie(id=uuid.uuid4(), title=title, original_title=title, year=1995)
    db.add(movie)
    await db.flush()
    return movie


async def _holding(
    db: AsyncSession, person: Profile, film: Movie, admin: Profile, *, guest_of: Profile
) -> Held:
    """A little of everything, for ``person``; their trip invites ``guest_of``, who also
    proposes a trip of their own that invites ``person`` (seeded by the other call)."""
    pid = person.id
    for day in (1, 2):
        db.add(
            WatchLog(id=uuid.uuid4(), movie_id=film.id, user_id=pid, watched_at=date(2026, 12, day))
        )
    diary = AssignedReview(
        id=uuid.uuid4(),
        kind="diary_entry",
        target_id=uuid.uuid4(),
        assigned_to=pid,
        snapshot={},
        wording={"title": film.title, "question": "Which film?", "evidence": "", "choices": []},
    )
    collection = AssignedReview(
        id=uuid.uuid4(), kind="titanic_disc", target_id=uuid.uuid4(), assigned_to=pid, snapshot={}
    )
    chat = AiConversation(id=uuid.uuid4(), user_id=pid)
    db.add_all([diary, collection, chat])
    await db.flush()
    for sequence, role in ((1, "user"), (2, "assistant")):
        db.add(
            AiMessage(
                id=uuid.uuid4(),
                conversation_id=chat.id,
                role=role,
                content=[{"type": "text", "text": "Do we own Heat?"}],
                text="Do we own Heat?",
                sequence=sequence,
            )
        )
    trip = CinemaTrip(
        id=uuid.uuid4(),
        client_request_id=uuid.uuid4(),
        proposer_id=pid,
        film_key="tmdb-891621",
        film_title="Wild Horse Nine",
        venue_name="ODEON Glasgow Quay",
        starts_utc=datetime(2027, 1, 9, 20, 10),
    )
    copy = CollectionItem(
        id=uuid.uuid4(),
        movie_id=film.id,
        formats=["blu_ray"],
        listing_status="in_collection",
        added_by=pid,
        added_at_utc=NOW,
    )
    db.add_all([trip, copy])
    await db.flush()
    db.add(CinemaTripInvitee(id=uuid.uuid4(), trip_id=trip.id, profile_id=guest_of.id))
    loan = Loan(
        id=uuid.uuid4(),
        collection_item_id=copy.id,
        borrower_name=person.display_name,
        borrower_profile_id=pid,
        lent_date=date(2026, 11, 1),
        returned_date=date(2026, 11, 20),
        state="back",
    )
    db.add_all(
        [
            loan,
            CraigNote(
                id=uuid.uuid4(),
                from_user_id=pid,
                body="It's me: the disc is at mine.",
                created_utc=NOW,
            ),
            HealthCheck(
                check_key=f"person:{pid}:notifications",
                ok=False,
                message=f"{person.display_name} has no phone getting notifications.",
                checked_utc=NOW,
            ),
            Notification(
                id=uuid.uuid4(),
                user_id=pid,
                category="releases",
                status="sent",
                sent_at_utc=NOW,
                delivered_count=1,
                title="A trip",
                body="",
                created_at_utc=NOW,
            ),
            AdminAction(
                id=uuid.uuid4(),
                user_id=admin.id,
                action_type="create",
                target_table="profiles",
                target_id=str(pid),
                changes={"displayName": person.display_name, "access": "member"},
            ),
        ]
    )
    await db.flush()
    db.add(
        AdminAction(
            id=uuid.uuid4(),
            user_id=admin.id,
            action_type="create",
            target_table=LOANS_TABLE,
            target_id=str(loan.id),
            changes={"borrower": person.display_name, "borrower_profile": str(pid)},
        )
    )
    await db.flush()
    return Held(person, trip.id, diary.id, collection.id, loan.id, copy.id)


@pytest_asyncio.fixture
async def pair(api_session: AsyncSession, admin: Profile) -> tuple[Held, Held]:
    """The person who leaves (paused, as the erase needs) and the person who stays."""
    leaver = await _person(api_session, "Leaver", UserRole.member, active=False)
    stayer = await _person(api_session, "Stayer", UserRole.member)
    film = await _film(api_session, "AS6 Heat")
    leaving = await _holding(api_session, leaver, film, admin, guest_of=stayer)
    staying = await _holding(api_session, stayer, film, admin, guest_of=leaver)
    return leaving, staying


def _by_line(plan: dict[str, Any]) -> dict[tuple[str, str], tuple[int, int]]:
    return {(ln["table"], ln["effect"]): (ln["count"], ln["others"]) for ln in plan["lines"]}


async def _plan(client: AsyncClient, person: Profile) -> dict[str, Any]:
    answer = await client.get(f"/api/v1/admin/people/{person.id}/erase")
    assert answer.status_code == 200, answer.text
    body: dict[str, Any] = answer.json()
    return body


async def _rows(db: AsyncSession, model: Any, *where: Any) -> int:
    return int(await db.scalar(select(func.count()).select_from(model).where(*where)) or 0)


# ── Guards: the plan's idea of a delete is the database's ──────────────────────────


async def test_every_key_to_a_person_is_the_databases_own(api_session: AsyncSession) -> None:
    """The dry run counts from the models' foreign keys and the erase relies on the database's:
    the two must agree, key for key and rule for rule, or the screen would promise one thing
    and the delete do another."""
    rules = {"c": "CASCADE", "n": "SET NULL", "r": "RESTRICT", "a": "NO ACTION", "d": "SET DEFAULT"}
    rows = (
        await api_session.execute(
            text(
                "SELECT c.conrelid::regclass::text, a.attname, c.confdeltype::text "
                "FROM pg_constraint c JOIN pg_attribute a "
                "ON a.attrelid = c.conrelid AND a.attnum = c.conkey[1] "
                "WHERE c.contype = 'f' AND c.confrelid = 'profiles'::regclass"
            )
        )
    ).all()
    database = sorted((table, column, rules[rule]) for table, column, rule in rows)
    models = [(key.table.name, key.column, key.on_delete) for key in service.profile_keys()]
    assert database == models
    # The one key that refuses a delete is the diary question's, handled by hand.
    assert [k for k in models if k[2] not in ("CASCADE", "SET NULL")] == [
        ("assigned_reviews", "assigned_to", "RESTRICT")
    ]


def test_every_line_the_plan_can_write_is_worded() -> None:
    """A table added later gets a line on the screen in words, not its table name."""
    keys = service.profile_keys()
    wanted = {(name, "deleted") for name in service.deleted_rows(uuid.uuid4())}
    wanted |= {
        (key.table.name, "unlinked")
        for key in keys
        if key.on_delete == "SET NULL" and (key.table.name, key.column) not in service.BY_HAND
    }
    wanted |= {
        (service.PROFILES, "deleted"),
        ("assigned_reviews", "reassigned"),
        ("loans", "renamed"),
        ("admin_actions", "renamed"),
    }
    assert sorted(wanted - set(service.LABELS)) == []
    assert all(one and many for one, many in service.LABELS.values())


# ── The dry run ──────────────────────────────────────────────────────────────


async def test_the_dry_run_counts_each_table_and_writes_nothing(
    client: AsyncClient, api_session: AsyncSession, pair: tuple[Held, Held]
) -> None:
    leaving, staying = pair
    before = await _rows(api_session, WatchLog)

    plan = await _plan(client, leaving.person)

    lines = _by_line(plan)
    assert plan["blockers"] == []
    assert plan["access"] == "member" and plan["displayName"] == leaving.person.display_name
    assert lines[("profiles", "deleted")] == (1, 0)
    assert lines[("watch_log", "deleted")] == (2, 0)
    assert lines[("assigned_reviews", "deleted")] == (1, 0)
    assert lines[("assigned_reviews", "reassigned")] == (1, 0)
    assert lines[("ai_conversations", "deleted")] == (1, 0)
    assert lines[("ai_messages", "deleted")] == (2, 0)
    assert lines[("cinema_trips", "deleted")] == (1, 0)
    # Their invitation to the other trip, and the other person's to theirs, which goes with it.
    assert lines[("cinema_trip_invitees", "deleted")] == (2, 1)
    assert lines[("notifications", "deleted")] == (1, 0)
    assert lines[("craig_notes", "deleted")] == (1, 0)
    assert lines[("health_checks", "deleted")] == (1, 0)
    assert lines[("loans", "renamed")] == (1, 0)
    assert lines[("admin_actions", "renamed")] == (2, 0)
    assert lines[("collection_items", "unlinked")] == (1, 0)
    assert plan["total"] == sum(line["count"] for line in plan["lines"])
    labels = {(ln["table"], ln["effect"]): ln["label"] for ln in plan["lines"]}
    assert labels[("watch_log", "deleted")] == "watches"
    assert labels[("profiles", "deleted")] == "their account"
    assert labels[("collection_items", "unlinked")] == "copy they added"
    # The order the screen reads: deleted, moved, renamed, kept; the account first.
    effects = [line["effect"] for line in plan["lines"]]
    assert effects == sorted(effects, key=service.EFFECTS.index)
    assert plan["lines"][0]["table"] == "profiles"
    assert len(plan["fingerprint"]) == 16

    # A dry run: nothing moved.
    assert await _rows(api_session, WatchLog) == before
    assert await api_session.get(Profile, leaving.person.id) is not None
    # The person who stays is counted for nothing of the leaver's.
    stays = _by_line(await _plan(client, staying.person))
    assert stays[("cinema_trip_invitees", "deleted")] == (2, 1)


async def test_an_active_person_or_a_disc_still_lent_stops_the_erase(
    client: AsyncClient, api_session: AsyncSession, pair: tuple[Held, Held]
) -> None:
    leaving, staying = pair
    # Active: pausing first is the step that can be undone.
    active = await _plan(client, staying.person)
    assert active["blockers"] == [service.PAUSE_FIRST]

    loan = await api_session.get(Loan, leaving.loan)
    assert loan is not None
    loan.returned_date, loan.state = None, "out"
    await api_session.flush()
    lent = await _plan(client, leaving.person)
    assert lent["blockers"] == [
        "1 disc is lent to them or asked for. Close it on Loans first, so the app still knows "
        "where each disc is."
    ]
    answer = await client.post(
        f"/api/v1/admin/people/{leaving.person.id}/erase",
        json={"confirmName": leaving.person.display_name, "fingerprint": lent["fingerprint"]},
    )
    assert answer.status_code == 409 and answer.json()["detail"] == lent["blockers"][0]
    assert await api_session.get(Profile, leaving.person.id) is not None


async def test_the_erase_never_reaches_an_admin_or_the_admin_erasing(
    client: AsyncClient, api_session: AsyncSession, admin: Profile
) -> None:
    other_admin = await _person(api_session, "Other admin", UserRole.admin, active=False)
    for target in (admin, other_admin):
        answer = await client.get(f"/api/v1/admin/people/{target.id}/erase")
        assert answer.status_code == 403 and answer.json()["detail"] == NEVER_AN_ADMIN
        posted = await client.post(
            f"/api/v1/admin/people/{target.id}/erase",
            json={"confirmName": target.display_name, "fingerprint": "0" * 16},
        )
        assert posted.status_code == 403


# ── The erase ───────────────────────────────────────────────────────────────


async def test_the_erase_runs_at_the_dry_runs_counts_in_one_audited_transaction(
    client: AsyncClient, api_session: AsyncSession, pair: tuple[Held, Held], admin: Profile
) -> None:
    leaving, staying = pair
    gone, stays = leaving.person.id, staying.person.id
    name = leaving.person.display_name
    plan = await _plan(client, leaving.person)

    answer = await client.post(
        f"/api/v1/admin/people/{gone}/erase",
        json={"confirmName": f"  {name.lower()} ", "fingerprint": plan["fingerprint"]},
    )

    assert answer.status_code == 200, answer.text
    done = answer.json()
    assert done["lines"] == plan["lines"] and done["total"] == plan["total"]
    api_session.expunge_all()
    # Gone: the account and what was theirs.
    assert await api_session.get(Profile, gone) is None
    assert await _rows(api_session, WatchLog, WatchLog.user_id == gone) == 0
    assert await api_session.get(CinemaTrip, leaving.trip) is None
    assert await api_session.get(AssignedReview, leaving.diary_question) is None
    assert await _rows(api_session, CraigNote, CraigNote.from_user_id == gone) == 0
    assert await _rows(api_session, AiConversation, AiConversation.user_id == gone) == 0
    assert await _rows(api_session, HealthCheck, HealthCheck.check_key.contains(str(gone))) == 0
    assert await _rows(api_session, Notification, Notification.user_id == gone) == 0
    # Moved to the admin: the collection's question still wants an answer.
    moved = await api_session.get(AssignedReview, leaving.collection_question)
    assert moved is not None and moved.assigned_to == admin.id
    # Kept without them: the copy, and the loan with their name replaced.
    copy = await api_session.get(CollectionItem, leaving.copy)
    assert copy is not None and copy.added_by is None
    loan = await api_session.get(Loan, leaving.loan)
    assert loan is not None
    assert (loan.borrower_name, loan.borrower_profile_id) == (service.ERASED_NAME, None)
    # Their name is nowhere in the audit log; the entries about them say who left instead.
    named = await api_session.scalar(
        select(func.count()).where(
            func.lower(AdminAction.changes.cast(Text)).contains(name.lower())
        )
    )
    assert named == 0
    created = await api_session.scalar(
        select(AdminAction).where(
            AdminAction.target_table == "profiles",
            AdminAction.target_id == str(gone),
            AdminAction.action_type == "create",
        )
    )
    assert created is not None and created.changes == {
        "displayName": service.ERASED_NAME,
        "access": "member",
    }
    # One audit row for the erase: who did it, the counts and the access, never the name.
    erased = await api_session.scalar(
        select(AdminAction).where(
            AdminAction.target_table == "profiles",
            AdminAction.target_id == str(gone),
            AdminAction.action_type == "delete",
        )
    )
    assert erased is not None and erased.user_id == admin.id
    assert erased.changes is not None
    record = erased.changes["erased"]
    assert record["access"] == "member"
    assert record["deleted"]["watch_log"] == 2 and record["deleted"]["profiles"] == 1
    assert record["reassigned"] == {"assigned_reviews": 1}
    assert record["renamed"] == {"admin_actions": 2, "loans": 1}
    assert record["unlinked"] == {"collection_items": 1}

    # The person who stays keeps everything of theirs, but their invitation to the trip that
    # went: the dry run said so ("2 … 1 of them someone else's").
    assert await api_session.get(Profile, stays) is not None
    assert await _rows(api_session, WatchLog, WatchLog.user_id == stays) == 2
    assert await api_session.get(CinemaTrip, staying.trip) is not None
    assert await api_session.get(AssignedReview, staying.diary_question) is not None
    assert await _rows(api_session, CraigNote, CraigNote.from_user_id == stays) == 1
    assert await _rows(api_session, CinemaTripInvitee, CinemaTripInvitee.profile_id == stays) == 0
    stayer_loan = await api_session.get(Loan, staying.loan)
    assert stayer_loan is not None and stayer_loan.borrower_profile_id == stays


async def test_the_erase_refuses_a_changed_plan_or_an_untyped_name(
    client: AsyncClient, api_session: AsyncSession, pair: tuple[Held, Held]
) -> None:
    leaving, _ = pair
    plan = await _plan(client, leaving.person)
    url = f"/api/v1/admin/people/{leaving.person.id}/erase"

    wrong = await client.post(
        url, json={"confirmName": "Someone", "fingerprint": plan["fingerprint"]}
    )
    assert wrong.status_code == 422 and wrong.json()["detail"] == service.NAME_MISMATCH

    # A watch arrives after the dry run (the weekly sync, say): the counts are no longer the
    # ones the admin was shown, so nothing is erased.
    film = await _film(api_session, "AS6 Late watch")
    api_session.add(
        WatchLog(
            id=uuid.uuid4(),
            movie_id=film.id,
            user_id=leaving.person.id,
            watched_at=date(2026, 12, 24),
        )
    )
    await api_session.flush()
    stale = await client.post(
        url, json={"confirmName": leaving.person.display_name, "fingerprint": plan["fingerprint"]}
    )
    assert stale.status_code == 409 and stale.json()["detail"] == service.PLAN_CHANGED
    assert await api_session.get(Profile, leaving.person.id) is not None
    assert await _rows(api_session, WatchLog, WatchLog.user_id == leaving.person.id) == 3


@pytest.mark.parametrize("missing", [str(uuid.uuid4())])
async def test_the_dry_run_of_nobody_is_a_404(client: AsyncClient, missing: str) -> None:
    answer = await client.get(f"/api/v1/admin/people/{missing}/erase")
    assert answer.status_code == 404
