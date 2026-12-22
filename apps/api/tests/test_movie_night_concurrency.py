"""Two likes cast at the same moment make exactly one match — Batch Z1 (`DECISIONS.md` #287).

Batch 38's WebKit run saw two votes, cast milliseconds apart, both miss the match: each
transaction looked for one seeing only its own uncommitted like. `record_vote` now holds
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
the other picks it, are the same race and are run the same way. AL4 (#422) gave a night more to
decide: settling on a film, finishing, leaving and opening it all change what everyone who is in
agrees on, and two of any of them at once must leave one answer. AL5 asks everyone who was in "Did
you watch it?", and two people may answer it at once.

Skipped when ``DATABASE_URL`` is unset. CI always sets it and applies migrations first.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator, Coroutine
from datetime import timedelta
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import delete, func, select, text, update
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from src.clock import utcnow
from src.config import Settings
from src.models.movie import Movie
from src.models.movie_night import (
    MovieNightParticipant,
    MovieNightSession,
    MovieNightSuggestion,
    MovieNightVote,
    new_invite_token,
)
from src.models.notification import Notification
from src.models.profile import Profile, UserRole
from src.models.watch_log import WatchLog
from src.services.movie_night import deciding, diary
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


# ---------------------------------------------------------------------------
# AL4 (#422): settling, finishing, leaving and opening, at the same moment
# ---------------------------------------------------------------------------


class _Room:
    """What the room was told, and whether to hold each writer open between its reads and its
    writes, which is the window a race lives in."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.widen = False
        self.said: list[tuple[uuid.UUID, str]] = []
        publish, agreed = night.publish, night.agreed_films

        async def hold_open(*args: object, **kwargs: object) -> list:
            found = await agreed(*args, **kwargs)  # type: ignore[arg-type]
            if self.widen:
                await asyncio.sleep(PAUSE_SECONDS)
            return found

        async def tell(db: AsyncSession, session_id: uuid.UUID, kind: str, data: dict) -> None:
            await publish(db, session_id, kind, data)
            self.said.append((session_id, kind))
            if self.widen and kind in ("vote", "people"):
                await asyncio.sleep(PAUSE_SECONDS)

        for module in (night, deciding):
            monkeypatch.setattr(module, "publish", tell)
            monkeypatch.setattr(module, "agreed_films", hold_open)

    def times(self, session_id: uuid.UUID, kind: str) -> int:
        return self.said.count((session_id, kind))


@pytest_asyncio.fixture
async def third(engine: AsyncEngine) -> AsyncIterator[uuid.UUID]:
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    person = uuid.uuid4()
    async with sessionmaker() as db:
        db.add(Profile(id=person, display_name=f"al4-{person.hex[:12]}", role=UserRole.member))
        await db.commit()
    try:
        yield person
    finally:
        async with sessionmaker() as db:
            await db.execute(delete(Profile).where(Profile.id == person))
            await db.commit()


async def _act(
    sessionmaker: async_sessionmaker[AsyncSession],
    session_id: uuid.UUID,
    person: uuid.UUID,
    what: str,
    card: uuid.UUID | None = None,
) -> bool:
    """One tap on one phone, as its endpoint does it: its own session, then commit. False when
    the night would not take it."""
    async with sessionmaker() as db:
        session = await db.get(MovieNightSession, session_id)
        user = await db.get(Profile, person)
        assert session is not None and user is not None
        try:
            if what in ("pick", "take back"):
                suggestion = await db.get(MovieNightSuggestion, card)
                assert suggestion is not None
                await night.record_vote(
                    db, session=session, user=user, suggestion=suggestion, liked=what == "pick"
                )
            elif what == "settle":
                assert card is not None
                await deciding.settle(db, session=session, user=user, suggestion_id=card)
            elif what == "finish":
                await deciding.finish(db, session=session, user=user, done=True)
            elif what == "leave":
                await deciding.cant_make_it(db, session=session, user=user, can=False)
            else:
                assert what == "open"
                await deciding.opened(db, session=session, user=user)
        except night.NightRefused:
            await db.rollback()
            return False
        await db.commit()
        return True


async def _together(round_: int, *taps: Coroutine[Any, Any, bool]) -> list[bool]:
    """Both at once, each a moment ahead of the other as often as not: well inside the window the
    widened nights hold open. A deadlock would be refused by Postgres after a second."""

    async def a_moment_later(tap: Coroutine[Any, Any, bool]) -> bool:
        await asyncio.sleep(PAUSE_SECONDS / 10)
        return await tap

    return await asyncio.wait_for(
        asyncio.gather(
            *(tap if at == round_ % 2 else a_moment_later(tap) for at, tap in enumerate(taps))
        ),
        timeout=10,
    )


async def _night_with_two_films(
    sessionmaker: async_sessionmaker[AsyncSession], *people: uuid.UUID
) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
    """A committed night with two films on it that nobody has picked."""
    session_id, first = await _night(sessionmaker, (people[0], people[1]))
    async with sessionmaker() as db:
        session = await db.get(MovieNightSession, session_id)
        creator = await db.get(Profile, people[0])
        assert session is not None and creator is not None
        for person in people[2:]:
            db.add(MovieNightParticipant(id=uuid.uuid4(), session_id=session_id, user_id=person))
        second = await night.add_suggestion(
            db, session=session, user=creator, tmdb_id=1202, title="Basement Ballet", year=2015
        )
        await db.commit()
        return session_id, first, second.id


async def _pushed(
    sessionmaker: async_sessionmaker[AsyncSession], session_id: uuid.UUID, about: str
) -> list[uuid.UUID]:
    async with sessionmaker() as db:
        return list(
            await db.scalars(
                select(Notification.user_id).where(
                    Notification.dedupe_key.like(f"movie-night-{about}:{session_id}:%")
                )
            )
        )


async def _stored(
    sessionmaker: async_sessionmaker[AsyncSession], session_id: uuid.UUID
) -> MovieNightSession:
    async with sessionmaker() as db:
        session = await db.get(MovieNightSession, session_id)
        assert session is not None
        return session


async def test_two_people_settling_on_different_films_at_once_leave_one(
    engine: AsyncEngine,
    people: tuple[uuid.UUID, uuid.UUID],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    room = _Room(monkeypatch)
    for round_ in range(NIGHTS):
        room.widen = False
        session_id, *films = await _night_with_two_films(sessionmaker, *people)
        for person in people:
            for film in films:
                await _act(sessionmaker, session_id, person, "pick", film)
        room.widen = round_ >= NIGHTS // 2

        settled = await _together(
            round_,
            _act(sessionmaker, session_id, people[0], "settle", films[0]),
            _act(sessionmaker, session_id, people[1], "settle", films[1]),
        )

        assert sorted(settled) == [False, True], f"night {round_}: one of them"
        winner = settled.index(True)
        stored = await _stored(sessionmaker, session_id)
        assert (stored.settled_suggestion_id, stored.settled_by) == (films[winner], people[winner])
        assert stored.matched_suggestion_id == films[winner]
        assert room.times(session_id, "settled") == 1
        assert await _pushed(sessionmaker, session_id, "settled") == [people[1 - winner]]


async def test_settling_on_a_film_as_its_pick_is_taken_back_is_one_or_the_other(
    engine: AsyncEngine,
    people: tuple[uuid.UUID, uuid.UUID],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Never settled on a film somebody has just said no to."""
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    room = _Room(monkeypatch)
    seen = set()
    for round_ in range(NIGHTS):
        room.widen = False
        session_id, film, other = await _night_with_two_films(sessionmaker, *people)
        for person in people:
            for card in (film, other):
                await _act(sessionmaker, session_id, person, "pick", card)
        room.widen = round_ >= NIGHTS // 2

        settled, taken_back = await _together(
            round_,
            _act(sessionmaker, session_id, people[0], "settle", film),
            _act(sessionmaker, session_id, people[1], "take back", film),
        )

        assert settled is not taken_back, f"night {round_}"
        seen.add(settled)
        stored = await _stored(sessionmaker, session_id)
        async with sessionmaker() as db:
            liked = await db.scalar(
                select(func.count())
                .select_from(MovieNightVote)
                .where(MovieNightVote.suggestion_id == film, MovieNightVote.liked.is_(True))
            )
        if settled:
            assert (stored.settled_suggestion_id, stored.matched_suggestion_id, liked) == (
                film,
                film,
                2,
            )
        else:
            assert (stored.settled_suggestion_id, stored.matched_suggestion_id, liked) == (
                None,
                other,
                1,
            )
            assert await _pushed(sessionmaker, session_id, "settled") == []
    assert seen == {True, False}, "each got there first at least once"


async def test_two_people_finishing_at_once_are_both_shown_what_came_closest(
    engine: AsyncEngine,
    people: tuple[uuid.UUID, uuid.UUID],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Whoever was second is looking at it, and the first is told. Without the lock each would
    see the other still choosing, and nobody would be."""
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    room = _Room(monkeypatch)
    for round_ in range(NIGHTS):
        room.widen = False
        session_id, *films = await _night_with_two_films(sessionmaker, *people)
        for person, film in zip(people, films, strict=True):
            await _act(sessionmaker, session_id, person, "pick", film)
        room.widen = round_ >= NIGHTS // 2

        assert await _together(
            round_, *(_act(sessionmaker, session_id, person, "finish") for person in people)
        ) == [True, True]

        told = await _pushed(sessionmaker, session_id, "closest")
        assert len(told) == 1 and told[0] in people, f"night {round_}: {len(told)} told"
        assert (await _stored(sessionmaker, session_id)).matched_suggestion_id is None


async def test_somebody_leaving_as_the_last_pick_is_made_is_one_match(
    engine: AsyncEngine,
    people: tuple[uuid.UUID, uuid.UUID],
    third: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    room = _Room(monkeypatch)
    for round_ in range(NIGHTS):
        room.widen = False
        session_id, film, _ = await _night_with_two_films(sessionmaker, *people, third)
        await _act(sessionmaker, session_id, third, "open")
        await _act(sessionmaker, session_id, people[0], "pick", film)
        room.widen = round_ >= NIGHTS // 2

        await _together(
            round_,
            _act(sessionmaker, session_id, people[1], "pick", film),
            _act(sessionmaker, session_id, third, "leave"),
        )

        assert (await _stored(sessionmaker, session_id)).matched_suggestion_id == film
        assert room.times(session_id, "match") == 1, f"night {round_}"
        assert set(await _pushed(sessionmaker, session_id, "match")) == set(people)


async def test_somebody_opening_it_as_the_others_agree_always_has_a_say(
    engine: AsyncEngine,
    people: tuple[uuid.UUID, uuid.UUID],
    third: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Whichever came first, the film waits for the newcomer. Without the lock the pick counts
    them out and the opening does not see the pick, and the match stands without them."""
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    room = _Room(monkeypatch)
    for round_ in range(NIGHTS):
        room.widen = False
        session_id, film, _ = await _night_with_two_films(sessionmaker, *people, third)
        await _act(sessionmaker, session_id, people[0], "pick", film)
        room.widen = round_ >= NIGHTS // 2

        await _together(
            round_,
            _act(sessionmaker, session_id, people[1], "pick", film),
            _act(sessionmaker, session_id, third, "open"),
        )

        stored = await _stored(sessionmaker, session_id)
        assert stored.matched_suggestion_id is None, f"night {round_}"
        await _act(sessionmaker, session_id, third, "pick", film)
        assert (await _stored(sessionmaker, session_id)).matched_suggestion_id == film


# ---------------------------------------------------------------------------
# AL5 (#422): "Did you watch it?", answered twice in the same moment
# ---------------------------------------------------------------------------

#: A film of this test's own, as nobody owns it until it is logged.
WATCHED_TMDB_ID = 1203


@pytest_asyncio.fixture
async def logged_film(engine: AsyncEngine) -> AsyncIterator[None]:
    """Logging it makes its row, so take that away again, with what hangs off it."""
    yield
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    async with sessionmaker() as db:
        await db.execute(text("SET LOCAL app.permanent_delete = 'on'"))
        film = select(Movie.id).where(Movie.tmdb_id == WATCHED_TMDB_ID).scalar_subquery()
        await db.execute(delete(WatchLog).where(WatchLog.movie_id == film))
        await db.execute(delete(Movie).where(Movie.tmdb_id == WATCHED_TMDB_ID))
        await db.commit()


async def _settled_last_night(
    sessionmaker: async_sessionmaker[AsyncSession], *people: uuid.UUID
) -> uuid.UUID:
    session_id, _ = await _night(sessionmaker, (people[0], people[1]))
    async with sessionmaker() as db:
        session = await db.get(MovieNightSession, session_id)
        creator = await db.get(Profile, people[0])
        assert session is not None and creator is not None
        card = await night.add_suggestion(
            db,
            session=session,
            user=creator,
            tmdb_id=WATCHED_TMDB_ID,
            title="Attic Ballad",
            year=2016,
        )
        for person in people:
            user = await db.get(Profile, person)
            assert user is not None
            await night.record_vote(db, session=session, user=user, suggestion=card, liked=True)
        await deciding.settle(db, session=session, user=creator, suggestion_id=card.id)
        session.settled_at_utc = utcnow() - timedelta(hours=26)
        await db.commit()
    return session_id


async def _answer(
    sessionmaker: async_sessionmaker[AsyncSession],
    session_id: uuid.UUID,
    person: uuid.UUID,
    *,
    watched: bool,
    everyone: bool,
) -> bool:
    """One tap on one phone. False when somebody has already said otherwise."""
    async with sessionmaker() as db:
        session = await db.get(MovieNightSession, session_id)
        user = await db.get(Profile, person)
        assert session is not None and user is not None
        try:
            await diary.say_watched(
                db, session=session, user=user, watched=watched, everyone=everyone
            )
        except night.NightRefused:
            await db.rollback()
            return False
        await db.commit()
        return True


async def _watched(
    sessionmaker: async_sessionmaker[AsyncSession], session_id: uuid.UUID
) -> tuple[dict[uuid.UUID, bool | None], list[uuid.UUID]]:
    """What is recorded of each person, and whose diary has it. Their viewings then go, so that the
    next night starts as this one did."""
    async with sessionmaker() as db:
        said = dict(
            (
                await db.execute(
                    select(MovieNightParticipant.user_id, MovieNightParticipant.watched).where(
                        MovieNightParticipant.session_id == session_id
                    )
                )
            )
            .tuples()
            .all()
        )
        film = select(Movie.id).where(Movie.tmdb_id == WATCHED_TMDB_ID).scalar_subquery()
        diaries = list(await db.scalars(select(WatchLog.user_id).where(WatchLog.movie_id == film)))
        await db.execute(delete(WatchLog).where(WatchLog.movie_id == film))
        await db.commit()
    return said, diaries


@pytest.fixture
def slow_reads(monkeypatch: pytest.MonkeyPatch) -> None:
    """Hold each answer open between reading what has been said and writing its own."""
    read = diary.viewings_that_evening

    async def and_wait(*args: Any) -> dict[uuid.UUID, WatchLog]:
        found = await read(*args)
        await asyncio.sleep(PAUSE_SECONDS)
        return found

    monkeypatch.setattr(diary, "viewings_that_evening", and_wait)


async def test_two_people_logging_it_for_both_at_once_write_one_viewing_each(
    engine: AsyncEngine,
    people: tuple[uuid.UUID, uuid.UUID],
    logged_film: None,
    slow_reads: None,
) -> None:
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    for round_ in range(NIGHTS // 2):
        session_id = await _settled_last_night(sessionmaker, *people)

        assert await _together(
            round_,
            *(
                _answer(sessionmaker, session_id, person, watched=True, everyone=True)
                for person in people
            ),
        ) == [True, True]

        said, diaries = await _watched(sessionmaker, session_id)
        assert said == dict.fromkeys(people, True), f"night {round_}"
        assert sorted(diaries) == sorted(people), f"night {round_}"


async def test_yes_for_both_as_the_other_says_they_didnt_leaves_one_story(
    engine: AsyncEngine,
    people: tuple[uuid.UUID, uuid.UUID],
    logged_film: None,
    slow_reads: None,
) -> None:
    """Whichever came first stands: the second is refused, or speaks only for the first person."""
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    craig, mark = people
    seen: set[bool] = set()
    for round_ in range(NIGHTS // 2):
        session_id = await _settled_last_night(sessionmaker, *people)

        for_both, not_me = await _together(
            round_,
            _answer(sessionmaker, session_id, craig, watched=True, everyone=True),
            _answer(sessionmaker, session_id, mark, watched=False, everyone=False),
        )

        assert for_both is True
        seen.add(not_me)
        said, diaries = await _watched(sessionmaker, session_id)
        assert said == {craig: True, mark: not not_me}, f"night {round_}"
        assert sorted(diaries) == sorted([craig] if not_me else people), f"night {round_}"
    assert seen == {True, False}, "each got there first at least once"


# ---------------------------------------------------------------------------
# AO1 (#434): which film it was, said by two people in the same moment
# ---------------------------------------------------------------------------

#: The second film of a night nobody settled, as nobody owns it until it is logged.
OTHER_TMDB_ID = 1204


@pytest_asyncio.fixture
async def two_logged_films(engine: AsyncEngine) -> AsyncIterator[None]:
    """Logging either makes its row, so take both away again, with what hangs off them."""
    yield
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    async with sessionmaker() as db:
        await db.execute(text("SET LOCAL app.permanent_delete = 'on'"))
        films = select(Movie.id).where(Movie.tmdb_id.in_([WATCHED_TMDB_ID, OTHER_TMDB_ID]))
        await db.execute(delete(WatchLog).where(WatchLog.movie_id.in_(films)))
        await db.execute(delete(Movie).where(Movie.tmdb_id.in_([WATCHED_TMDB_ID, OTHER_TMDB_ID])))
        await db.commit()


async def _unsettled_last_night(
    sessionmaker: async_sessionmaker[AsyncSession], *people: uuid.UUID
) -> tuple[uuid.UUID, list[uuid.UUID]]:
    """A night on which both picked both films, nobody settled, and the picks were yesterday."""
    session_id, _ = await _night(sessionmaker, (people[0], people[1]))
    async with sessionmaker() as db:
        session = await db.get(MovieNightSession, session_id)
        creator = await db.get(Profile, people[0])
        assert session is not None and creator is not None
        cards = [
            await night.add_suggestion(
                db, session=session, user=creator, tmdb_id=tmdb_id, title=title, year=2016
            )
            for tmdb_id, title in (
                (WATCHED_TMDB_ID, "Attic Ballad"),
                (OTHER_TMDB_ID, "Cellar Song"),
            )
        ]
        for person in people:
            user = await db.get(Profile, person)
            assert user is not None
            for card in cards:
                await night.record_vote(db, session=session, user=user, suggestion=card, liked=True)
        await db.execute(
            update(MovieNightVote)
            .where(MovieNightVote.session_id == session_id)
            .values(created_at_utc=utcnow() - timedelta(hours=26))
        )
        await db.commit()
    return session_id, [card.id for card in cards]


async def _choose(
    sessionmaker: async_sessionmaker[AsyncSession],
    session_id: uuid.UUID,
    person: uuid.UUID,
    card: uuid.UUID,
) -> bool:
    """ "We watched this", for everyone, on one phone. False when somebody has already said."""
    async with sessionmaker() as db:
        session = await db.get(MovieNightSession, session_id)
        user = await db.get(Profile, person)
        assert session is not None and user is not None
        try:
            await diary.say_watched(
                db, session=session, user=user, watched=True, everyone=True, suggestion_id=card
            )
        except night.NightRefused:
            await db.rollback()
            return False
        await db.commit()
        return True


async def test_two_people_saying_different_films_at_once_leave_one(
    engine: AsyncEngine,
    people: tuple[uuid.UUID, uuid.UUID],
    two_logged_films: None,
    slow_reads: None,
) -> None:
    """Whichever came first is the night's film, and the other is refused in words: never two
    films settled, or one film's viewings with the other film settled."""
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
    craig, mark = people
    for round_ in range(NIGHTS // 2):
        session_id, (first, second) = await _unsettled_last_night(sessionmaker, *people)

        answers = await _together(
            round_,
            _choose(sessionmaker, session_id, craig, first),
            _choose(sessionmaker, session_id, mark, second),
        )

        assert sorted(answers) == [False, True], f"night {round_}"
        settled = (await _stored(sessionmaker, session_id)).settled_suggestion_id
        assert settled == (first if answers[0] else second), f"night {round_}"
        async with sessionmaker() as db:
            card = await db.get(MovieNightSuggestion, settled)
            assert card is not None
            logged = set(
                await db.scalars(
                    select(Movie.tmdb_id)
                    .join(WatchLog, WatchLog.movie_id == Movie.id)
                    .where(WatchLog.user_id.in_(people), WatchLog.deleted_at.is_(None))
                    .where(Movie.tmdb_id.in_([WATCHED_TMDB_ID, OTHER_TMDB_ID]))
                )
            )
            assert logged == {card.tmdb_id}, f"night {round_}"
            await db.execute(text("SET LOCAL app.permanent_delete = 'on'"))
            films = select(Movie.id).where(Movie.tmdb_id.in_([WATCHED_TMDB_ID, OTHER_TMDB_ID]))
            await db.execute(delete(WatchLog).where(WatchLog.movie_id.in_(films)))
            await db.commit()
