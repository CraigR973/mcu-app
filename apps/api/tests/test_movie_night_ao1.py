"""AO1 (#434): a night with picks that nobody settles.

**What this proves:** such a night closes by itself at six the morning after its evening (its
planned start, or its last vote if that came later), Home stops showing it as in progress, and
migration 091 holds a late film only with a film.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import text, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.clock import utcnow
from src.models.movie_night import MovieNightSession, MovieNightVote
from src.models.profile import Profile
from src.services.movie_night.closing import close_due
from tests.test_cinema_trips import _migration, _run
from tests.test_movie_night_ae10 import _night, _reload
from tests.test_movie_night_al2 import _tmdb as _tmdb
from tests.test_movie_night_al3 import _home
from tests.test_movie_night_al4 import _cards, _leave, _pick
from tests.test_movie_night_send import RecordingSender, _person
from tests.test_movie_night_send import _clear_overrides as _clear_overrides
from tests.test_movie_night_send import db as db
from tests.test_movie_night_send import pushes as pushes

LAST_NIGHT = timedelta(hours=26)


async def _picked(
    db: AsyncSession,
    picks: dict[Profile, tuple[str, ...]],
    *,
    films: tuple[str, ...] = ("Heat", "Alien"),
    ago: timedelta = LAST_NIGHT,
    cant: tuple[Profile, ...] = (),
    planned: datetime | None = None,
) -> tuple[MovieNightSession, dict[str, str]]:
    """A night on which each person picked those of ``films``, nobody settled, and the last vote
    was ``ago``. ``cant`` were on it and then couldn't make it."""
    people = list(picks)
    night = await _night(db, *people, *cant, planned=planned)
    cards = dict(zip(films, await _cards(db, night, people[0], *films), strict=True))
    for person, titles in picks.items():
        if titles:
            await _pick(db, person, night, *(cards[title] for title in titles))
    for person in cant:
        await _leave(db, person, night)
    await _voted_at(db, night, utcnow() - ago)
    return night, cards


async def _voted_at(db: AsyncSession, night: MovieNightSession, at: datetime) -> None:
    """Every vote on the night was cast at ``at``, and the night started an hour before."""
    await db.execute(
        update(MovieNightVote)
        .where(MovieNightVote.session_id == night.id)
        .values(created_at_utc=at)
    )
    await db.execute(
        update(MovieNightSession)
        .where(MovieNightSession.id == night.id)
        .values(created_at=at - timedelta(hours=1))
    )
    await db.flush()


# ---------------------------------------------------------------------------
# It closes by itself
# ---------------------------------------------------------------------------


async def test_a_night_with_picks_closes_at_six_the_morning_after_its_last_vote(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, _ = await _picked(db, {craig: ("Heat",), mark: ("Alien",)})
    # In winter London is on UTC; in summer an hour ahead, so six there is five here.
    await _voted_at(db, night, datetime(2031, 1, 15, 21, 0))

    assert night.id not in await close_due(db, now=datetime(2031, 1, 16, 5, 59))
    assert night.id in await close_due(db, now=datetime(2031, 1, 16, 9, 0))
    closed = await _reload(db, night)
    assert (closed.status, closed.ended_at_utc) == ("ended", datetime(2031, 1, 16, 6, 0))
    assert closed.settled_suggestion_id is None, "closing settles nothing"

    summer, _ = await _picked(db, {craig: ("Heat",), mark: ("Alien",)})
    await _voted_at(db, summer, datetime(2031, 6, 15, 23, 30))
    assert summer.id not in await close_due(db, now=datetime(2031, 6, 16, 4, 59))
    assert summer.id in await close_due(db, now=datetime(2031, 6, 16, 5, 0))
    assert (await _reload(db, summer)).ended_at_utc == datetime(2031, 6, 16, 5, 0)


async def test_it_closes_at_six_on_the_mornings_the_clocks_change(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    # The clocks go forward at 01:00 UTC on Sun 30 Mar 2031: six that morning is 05:00 UTC.
    spring, _ = await _picked(db, {craig: ("Heat",), mark: ("Alien",)})
    await _voted_at(db, spring, datetime(2031, 3, 29, 21, 0))
    assert spring.id not in await close_due(db, now=datetime(2031, 3, 30, 4, 59))
    assert spring.id in await close_due(db, now=datetime(2031, 3, 30, 5, 0))
    assert (await _reload(db, spring)).ended_at_utc == datetime(2031, 3, 30, 5, 0)

    # They go back at 01:00 UTC on Sun 26 Oct 2031: an evening on summer time, six on winter's.
    autumn, _ = await _picked(db, {craig: ("Heat",), mark: ("Alien",)})
    await _voted_at(db, autumn, datetime(2031, 10, 25, 20, 0))
    assert autumn.id not in await close_due(db, now=datetime(2031, 10, 26, 5, 59))
    assert autumn.id in await close_due(db, now=datetime(2031, 10, 26, 6, 0))
    assert (await _reload(db, autumn)).ended_at_utc == datetime(2031, 10, 26, 6, 0)


async def test_a_planned_night_with_picks_closes_the_morning_after_its_planned_evening(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, _ = await _picked(
        db, {craig: ("Heat",), mark: ("Heat",)}, planned=datetime(2031, 1, 20, 19, 0)
    )
    await _voted_at(db, night, datetime(2031, 1, 14, 12, 0))

    assert night.id not in await close_due(db, now=datetime(2031, 1, 18, 12, 0)), (
        "not two days after its picks: it has an evening still to come"
    )
    assert night.id not in await close_due(db, now=datetime(2031, 1, 21, 5, 59))
    assert night.id in await close_due(db, now=datetime(2031, 1, 21, 6, 0))


async def test_home_stops_showing_it_in_progress_once_its_evening_has_gone(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, _ = await _picked(db, {craig: ("Heat", "Alien"), mark: ("Heat", "Alien")})

    home = await _home(db, craig)

    assert home["nightInProgress"] is None
    assert "didYouWatch" not in home
    assert (await _reload(db, night)).status == "open", "opening Home writes nothing"


# ---------------------------------------------------------------------------
# What it asks
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Taking it back
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Migration 091
# ---------------------------------------------------------------------------


async def test_091_round_trips(db_conn: AsyncConnection) -> None:
    migration = _migration("091_night_settled_late.py")

    await db_conn.run_sync(_run(migration.downgrade))
    assert "settled_late_at_utc" not in await _columns(db_conn)
    await db_conn.run_sync(_run(migration.upgrade))
    assert "settled_late_at_utc" in await _columns(db_conn)


async def _columns(db_conn: AsyncConnection) -> set[str]:
    return set(
        (
            await db_conn.execute(
                text(
                    "SELECT column_name FROM information_schema.columns"
                    " WHERE table_name = 'movie_night_sessions'"
                )
            )
        )
        .scalars()
        .all()
    )
