"""Two phones at the same moment — Batch Z1 (`DECISIONS.md` #287), AT2 (#474).

**This needs real commits on two connections**, so it cannot use a rolled-back session: a race
between two transactions needs two transactions. The rows are its own (two throwaway profiles,
their films and their nights), removed in ``finally``.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from src.config import Settings
from src.models.movie_list import MovieListFilm, MovieListVote, Watchlist
from src.models.movie_night import MovieNightParticipant, MovieNightSession, new_invite_token
from src.models.profile import Profile, UserRole
from src.services.movie_list import OnList, add_film
from src.services.movie_night.deciding import settle
from src.services.movie_night.sessions import NightRefused
from tests.conftest import DATABASE_URL
from tests.unique_ids import unique_id

ROUNDS = 12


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
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    ids = (uuid.uuid4(), uuid.uuid4())
    async with sessions() as db:
        for person, role in zip(ids, (UserRole.admin, UserRole.viewer), strict=True):
            db.add(Profile(id=person, display_name=f"z1-{person.hex[:12]}", role=role))
        await db.commit()
    try:
        yield ids
    finally:
        async with sessions() as db:
            await db.execute(delete(MovieListFilm).where(MovieListFilm.added_by.in_(ids)))
            await db.execute(delete(Watchlist).where(Watchlist.created_by.in_(ids)))
            await db.execute(delete(Profile).where(Profile.id.in_(ids)))
            await db.commit()


async def _add(
    sessions: async_sessionmaker[AsyncSession], person: uuid.UUID, tmdb_id: int, on: OnList
) -> uuid.UUID:
    async with sessions() as db:
        user = await db.get_one(Profile, person)
        film, _ = await add_film(db, user=user, on=on, tmdb_id=tmdb_id, title="Rooftop Opera")
        await db.commit()
        return film.id


async def test_two_people_adding_one_film_at_once_make_one_card_with_two_upvotes(
    engine: AsyncEngine, people: tuple[uuid.UUID, uuid.UUID]
) -> None:
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    on = OnList(watchlist_id=uuid.uuid4())
    async with sessions() as db:
        db.add(Watchlist(id=on.watchlist_id, name="z1", created_by=people[0]))
        await db.commit()
    for _ in range(ROUNDS):
        tmdb_id = unique_id()
        first, second = await asyncio.gather(*(_add(sessions, p, tmdb_id, on) for p in people))
        assert first == second
        async with sessions() as db:
            voters = await db.scalars(
                select(MovieListVote.user_id).where(MovieListVote.film_id == first)
            )
            assert set(voters) == set(people)


async def test_two_people_choosing_different_films_at_once_leave_one(
    engine: AsyncEngine, people: tuple[uuid.UUID, uuid.UUID]
) -> None:
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    for round_ in range(ROUNDS):
        night_id = uuid.uuid4()
        async with sessions() as db:
            db.add(
                MovieNightSession(
                    id=night_id,
                    created_by=people[0],
                    invite_token=new_invite_token(),
                    filters={},
                )
            )
            await db.flush()
            for person in people:
                db.add(MovieNightParticipant(id=uuid.uuid4(), session_id=night_id, user_id=person))
            await db.commit()
        on = OnList(night_id=night_id)
        films = [await _add(sessions, people[0], unique_id(), on) for _ in range(2)]

        async def choose(person: uuid.UUID, film: uuid.UUID, night: uuid.UUID) -> bool:
            async with sessions() as db:
                session = await db.get_one(MovieNightSession, night)
                user = await db.get_one(Profile, person)
                try:
                    await settle(db, session=session, user=user, film_id=film)
                except NightRefused:
                    return False
                await db.commit()
                return True

        chosen = await asyncio.gather(
            *(choose(p, f, night_id) for p, f in zip(people, films, strict=True))
        )

        assert sorted(chosen) == [False, True], f"night {round_}: one of them"
        async with sessions() as db:
            stored = await db.get_one(MovieNightSession, night_id)
            assert stored.settled_by == people[chosen.index(True)]
            assert stored.settled_suggestion_id == stored.matched_suggestion_id
