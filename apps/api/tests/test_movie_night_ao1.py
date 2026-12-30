"""AO1 (#434): migration 091, which the app no longer reads from, still reverses."""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import text, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.models.movie_night import MovieNightSession, MovieNightVote
from tests.test_cinema_trips import _migration, _run
from tests.test_movie_night_send import _clear_overrides as _clear_overrides
from tests.test_movie_night_send import db as db
from tests.test_movie_night_send import pushes as pushes

LAST_NIGHT = timedelta(hours=26)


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
