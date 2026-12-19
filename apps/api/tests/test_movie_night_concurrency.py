"""Two likes cast at the same moment make exactly one match — Batch Z1 (`DECISIONS.md` #287).

Batch 38's WebKit run saw two votes, cast milliseconds apart, both miss the match: each
transaction ran `detect_match` seeing only its own uncommitted like. `record_vote` now holds
the night's row (`SELECT … FOR UPDATE`) until the vote commits, so the second voter waits and
then reads the first like.

**This needs real commits on two connections**, so it cannot live in `test_movie_night.py`,
whose session is rolled back: a race between two transactions needs two transactions. The
rows are its own (two throwaway profiles; deleting them cascades to their nights, votes and
notifications), removed in ``finally``.

Every night is cast twice at once, many times over. Half the nights widen the window: a
pause between the vote's write and the match check, the gap the race lives in. Without the
lock those nights end with no match at all, which is how this test was shown to bite.

AL2 (#422) made adding a film a pick too, so two people adding one film, or one adding it as
the other picks it, are the same race and are run the same way.

Skipped when ``DATABASE_URL`` is unset. CI always sets it and applies migrations first.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from sqlalchemy import delete, func, select, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from src.config import Settings
from src.models.movie_night import (
    MovieNightParticipant,
    MovieNightSession,
    MovieNightSuggestion,
    MovieNightVote,
    new_invite_token,
)
from src.models.notification import Notification
from src.models.profile import Profile, UserRole
from src.services.movie_night import sessions as night
from tests.conftest import DATABASE_URL

#: Nights cast at natural timing, and nights with the window held open.
NIGHTS = 20
#: Long enough that the second vote is always written inside the first one's window.
PAUSE_SECONDS = 0.05


@pytest_asyncio.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    if not DATABASE_URL:
        pytest.skip("DATABASE_URL not set — Postgres-backed tests skipped")
    built = create_async_engine(Settings(database_url=DATABASE_URL).database_url)
    try:
        yield built
    finally:
        await built.dispose()


@pytest_asyncio.fixture
async def people(engine: AsyncEngine) -> AsyncIterator[tuple[uuid.UUID, uuid.UUID]]:
    """Two throwaway people, removed afterwards with everything that hangs off them."""
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    ids = (uuid.uuid4(), uuid.uuid4())
    async with sessionmaker() as db:
        for person, role in zip(ids, (UserRole.admin, UserRole.viewer), strict=True):
            db.add(Profile(id=person, display_name=f"z1-{person.hex[:12]}", role=role))
        await db.commit()
    try:
        yield ids
    finally:
        async with sessionmaker() as db:
            await db.execute(delete(Profile).where(Profile.id.in_(ids)))
            await db.commit()


async def _night(
    sessionmaker: async_sessionmaker[AsyncSession], people: tuple[uuid.UUID, uuid.UUID]
) -> tuple[uuid.UUID, uuid.UUID]:
    """A committed night for both people, with one film on it nobody owns."""
    async with sessionmaker() as db:
        session = MovieNightSession(
            id=uuid.uuid4(),
            created_by=people[0],
            invite_token=new_invite_token(),
            filters={},
        )
        db.add(session)
        await db.flush()
        for person in people:
            db.add(MovieNightParticipant(id=uuid.uuid4(), session_id=session.id, user_id=person))
        await db.flush()
        creator = await db.get(Profile, people[0])
        assert creator is not None
        pick = await night.add_suggestion(
            db, session=session, user=creator, tmdb_id=1201, title="Rooftop Opera", year=2014
        )
        await db.commit()
        return session.id, pick.id


async def _like(
    sessionmaker: async_sessionmaker[AsyncSession],
    session_id: uuid.UUID,
    suggestion_id: uuid.UUID,
    person: uuid.UUID,
) -> night.Match | None:
    """One phone's like, as the vote endpoint casts it: its own session, then commit."""
    async with sessionmaker() as db:
        session = await db.get(MovieNightSession, session_id)
        suggestion = await db.get(MovieNightSuggestion, suggestion_id)
        user = await db.get(Profile, person)
        assert session is not None and suggestion is not None and user is not None
        match = await night.record_vote(
            db, session=session, user=user, suggestion=suggestion, liked=True
        )
        await db.commit()
        return match


async def test_two_likes_at_once_always_make_exactly_one_match(
    engine: AsyncEngine,
    people: tuple[uuid.UUID, uuid.UUID],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    real_publish = night.publish
    widen = False
    announced: list[uuid.UUID] = []

    async def publish(db: AsyncSession, session_id: uuid.UUID, kind: str, data: dict) -> None:
        await real_publish(db, session_id, kind, data)
        if kind == "match":
            announced.append(session_id)
        # `record_vote` tells the room between writing the vote and checking for a match:
        # holding it here keeps both votes written and both checks still to come.
        if kind == "vote" and widen:
            await asyncio.sleep(PAUSE_SECONDS)

    monkeypatch.setattr(night, "publish", publish)

    outcomes: list[str] = []
    for round_ in range(NIGHTS * 2):
        widen = round_ >= NIGHTS
        session_id, suggestion_id = await _night(sessionmaker, people)
        results = await asyncio.gather(
            _like(sessionmaker, session_id, suggestion_id, people[0]),
            _like(sessionmaker, session_id, suggestion_id, people[1]),
        )

        async with sessionmaker() as db:
            stored = await db.get(MovieNightSession, session_id)
            votes = list(
                (
                    await db.execute(
                        select(MovieNightVote).where(MovieNightVote.session_id == session_id)
                    )
                ).scalars()
            )
            pushes = await db.scalar(
                select(func.count())
                .select_from(Notification)
                .where(Notification.dedupe_key.like(f"movie-night-match:{session_id}:%"))
            )
        matches = sum(result is not None for result in results)
        outcomes.append(
            f"night {round_} ({'widened' if widen else 'natural'}): {matches} match(es), "
            f"{announced.count(session_id)} announcement(s), {pushes} push(es)"
        )
        assert stored is not None
        assert matches == 1, "\n".join(outcomes)
        assert announced.count(session_id) == 1, "\n".join(outcomes)
        assert pushes == 2, "\n".join(outcomes)
        assert stored.matched_suggestion_id == suggestion_id
        assert len(votes) == 2
        assert len({vote.announced_at_utc for vote in votes}) == 1
        assert votes[0].announced_at_utc is not None


async def test_two_people_promoting_one_random_pick_keep_the_first_credit_and_votes(
    engine: AsyncEngine,
    people: tuple[uuid.UUID, uuid.UUID],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    session_id, suggestion_id = await _night(sessionmaker, people)
    async with sessionmaker() as db:
        suggestion = await db.get(MovieNightSuggestion, suggestion_id)
        assert suggestion is not None
        suggestion.suggested_by = None
        await db.commit()
    await _like(sessionmaker, session_id, suggestion_id, people[0])

    first_written = asyncio.Event()
    release_first = asyncio.Event()
    real_publish = night.publish

    async def publish(db: AsyncSession, session_id: uuid.UUID, kind: str, data: dict) -> None:
        await real_publish(db, session_id, kind, data)
        if kind == "suggestion" and not first_written.is_set():
            first_written.set()
            await release_first.wait()

    monkeypatch.setattr(night, "publish", publish)
    app_name = f"aa4-{uuid.uuid4().hex}"

    async def promote(person: uuid.UUID, *, second: bool = False) -> uuid.UUID | None:
        async with sessionmaker() as db:
            if second:
                await db.execute(
                    text("SELECT set_config('application_name', :name, true)"), {"name": app_name}
                )
            session = await db.get(MovieNightSession, session_id)
            user = await db.get(Profile, person)
            assert session is not None and user is not None
            try:
                result = await night.add_suggestion(
                    db, session=session, user=user, tmdb_id=1201, title="Rooftop Opera"
                )
            except night.SuggestionRefused:
                await db.rollback()
                return None
            await db.commit()
            return result.id

    first = asyncio.create_task(promote(people[0]))
    second = None
    try:
        await asyncio.wait_for(first_written.wait(), timeout=5)
        second = asyncio.create_task(promote(people[1], second=True))

        async def wait_for_lock() -> None:
            async with engine.connect() as conn:
                while not await conn.scalar(
                    text(
                        "SELECT EXISTS (SELECT FROM pg_stat_activity "
                        "WHERE application_name = :name AND wait_event_type = 'Lock')"
                    ),
                    {"name": app_name},
                ):
                    # PG caches statistics per transaction; observe a fresh snapshot each time.
                    await conn.rollback()
                    await asyncio.sleep(0.01)

        await asyncio.wait_for(wait_for_lock(), timeout=5)
        release_first.set()
        results = await asyncio.gather(first, second)
        assert results == [suggestion_id, None]
        async with sessionmaker() as db:
            stored = await db.get(MovieNightSuggestion, suggestion_id)
            assert stored is not None and stored.suggested_by == people[0]
            assert (
                await db.scalar(
                    select(func.count())
                    .select_from(MovieNightVote)
                    .where(MovieNightVote.suggestion_id == suggestion_id)
                )
                == 1
            )
    finally:
        release_first.set()
        await asyncio.gather(
            first, *([second] if second is not None else []), return_exceptions=True
        )


async def _add(
    sessionmaker: async_sessionmaker[AsyncSession], session_id: uuid.UUID, person: uuid.UUID
) -> tuple[uuid.UUID, night.Match | None]:
    """One phone adding a film by name, as the endpoint does: its own session, then commit."""
    async with sessionmaker() as db:
        session = await db.get(MovieNightSession, session_id)
        user = await db.get(Profile, person)
        assert session is not None and user is not None
        added, match = await night.put_forward(
            db, session=session, user=user, tmdb_id=1201, title="Rooftop Opera", year=2014
        )
        await db.commit()
        return added.id, match


@pytest.mark.parametrize("other", ["adds it too", "picks it"])
async def test_adding_a_film_as_somebody_else_adds_or_picks_it_makes_one_match(
    engine: AsyncEngine,
    people: tuple[uuid.UUID, uuid.UUID],
    monkeypatch: pytest.MonkeyPatch,
    other: str,
) -> None:
    """AL2 (#422): adding a film is picking it, so two people can complete a match between them
    in the same instant: both adding one film, or one adding it as the other picks it. Each way
    leaves one card, two picks and one match told once, and neither waits on the other for ever:
    both take the night's row before any film's.

    Half the nights hold the first writer mid-way, as the two-likes test above does."""
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    real_publish = night.publish
    widen = False
    announced: list[uuid.UUID] = []

    async def publish(db: AsyncSession, session_id: uuid.UUID, kind: str, data: dict) -> None:
        await real_publish(db, session_id, kind, data)
        if kind == "match":
            announced.append(session_id)
        if kind in ("suggestion", "vote") and widen:
            await asyncio.sleep(PAUSE_SECONDS)

    monkeypatch.setattr(night, "publish", publish)

    for round_ in range(NIGHTS):
        widen = round_ >= NIGHTS // 2
        session_id, card_id = await _night(sessionmaker, people)
        async with sessionmaker() as db:
            card = await db.get(MovieNightSuggestion, card_id)
            assert card is not None
            if other == "picks it":
                # A film the night dealt, which one person adds by name as the other picks it.
                card.suggested_by = None
            else:
                await db.delete(card)
            await db.commit()

        async def second(session_id: uuid.UUID = session_id, card_id: uuid.UUID = card_id) -> None:
            if other == "picks it":
                await _like(sessionmaker, session_id, card_id, people[1])
            else:
                await _add(sessionmaker, session_id, people[1])

        # Either can get there first; a deadlock would be refused by Postgres after a second.
        pair = [_add(sessionmaker, session_id, people[0]), second()]
        await asyncio.wait_for(
            asyncio.gather(*(pair if round_ % 2 else reversed(pair))), timeout=10
        )

        async with sessionmaker() as db:
            stored = await db.get(MovieNightSession, session_id)
            films = list(
                await db.scalars(
                    select(MovieNightSuggestion).where(
                        MovieNightSuggestion.session_id == session_id,
                        MovieNightSuggestion.tmdb_id == 1201,
                    )
                )
            )
            votes = list(
                await db.scalars(
                    select(MovieNightVote).where(MovieNightVote.session_id == session_id)
                )
            )
            pushes = await db.scalar(
                select(func.count())
                .select_from(Notification)
                .where(Notification.dedupe_key.like(f"movie-night-match:{session_id}:%"))
            )
        assert len(films) == 1, f"night {round_}: one film, one card"
        assert {vote.user_id for vote in votes} == set(people)
        assert all(vote.liked and vote.suggestion_id == films[0].id for vote in votes)
        assert stored is not None and stored.matched_suggestion_id == films[0].id
        assert announced.count(session_id) == 1, f"night {round_}: told once"
        assert pushes == 2


@pytest.mark.parametrize("rollback_first", [False, True], ids=["commit", "rollback"])
async def test_concurrent_first_seed_waits_then_rechecks_the_committed_shortlist(
    engine: AsyncEngine,
    people: tuple[uuid.UUID, uuid.UUID],
    monkeypatch: pytest.MonkeyPatch,
    rollback_first: bool,
) -> None:
    """Candidate GET and Send must share one first-seed decision, even across workers."""
    from src.models.collection_item import CollectionItem
    from src.models.movie import Movie

    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    movie_id, session_id = uuid.uuid4(), uuid.uuid4()
    async with sessionmaker() as db:
        db.add(Movie(id=movie_id, title="Seeding race", original_title="Seeding race", year=2097))
        db.add(
            MovieNightSession(
                id=session_id,
                created_by=people[0],
                invite_token=new_invite_token(),
                filters={"decadeFrom": 2090, "decadeTo": 2099},
            )
        )
        await db.flush()
        db.add(CollectionItem(movie_id=movie_id, formats=["download"]))
        await db.commit()

    first_read, release_first, second_read = asyncio.Event(), asyncio.Event(), asyncio.Event()
    real_candidates = night.seeded_candidates
    selections: list[set[uuid.UUID]] = []

    async def candidates(db: AsyncSession, **kwargs: object) -> list[Movie]:
        rows = await real_candidates(db, **kwargs)
        selections.append({row.id for row in rows})
        if len(selections) == 1:
            first_read.set()
            await release_first.wait()
        else:
            second_read.set()
        return rows

    monkeypatch.setattr(night, "seeded_candidates", candidates)
    app_name = f"seed-{uuid.uuid4().hex}"

    async def seed(*, second: bool = False) -> None:
        async with sessionmaker() as db:
            if second:
                await db.execute(
                    text("SELECT set_config('application_name', :name, true)"), {"name": app_name}
                )
            session = await db.get(MovieNightSession, session_id)
            assert session is not None
            await night.ensure_seeded(db, session=session)
            if not second and rollback_first:
                await db.rollback()
            else:
                await db.commit()

    first = asyncio.create_task(seed())
    second = None
    try:
        await asyncio.wait_for(first_read.wait(), timeout=5)
        assert movie_id in selections[0]
        second = asyncio.create_task(seed(second=True))

        async def blocked_before_read() -> bool:
            async with engine.connect() as conn:
                while not second_read.is_set():
                    blocked = await conn.scalar(
                        text(
                            "SELECT EXISTS (SELECT FROM pg_stat_activity "
                            "WHERE application_name = :name AND wait_event_type = 'Lock')"
                        ),
                        {"name": app_name},
                    )
                    await conn.rollback()  # Refresh PostgreSQL's statistics snapshot.
                    if blocked:
                        return True
                    await asyncio.sleep(0.01)
                return False

        assert await asyncio.wait_for(blocked_before_read(), timeout=5), (
            "Second seeder read the empty shortlist before the first transaction finished"
        )
        release_first.set()
        await asyncio.wait_for(asyncio.gather(first, second), timeout=5)
        assert len(selections) == (2 if rollback_first else 1)
        async with sessionmaker() as db:
            rows = list(
                (
                    await db.execute(
                        select(MovieNightSuggestion.movie_id).where(
                            MovieNightSuggestion.session_id == session_id
                        )
                    )
                ).scalars()
            )
            assert len(rows) == len(set(rows))
            assert set(rows) == selections[0]
    finally:
        release_first.set()
        await asyncio.gather(
            first, *([second] if second is not None else []), return_exceptions=True
        )
        async with sessionmaker() as db:
            # This disposable test committed its own copy; ordinary DELETE soft-deletes it.
            await db.execute(text("SET LOCAL app.permanent_delete = 'on'"))
            await db.execute(delete(MovieNightSession).where(MovieNightSession.id == session_id))
            await db.execute(delete(CollectionItem).where(CollectionItem.movie_id == movie_id))
            await db.execute(delete(Movie).where(Movie.id == movie_id))
            await db.commit()
