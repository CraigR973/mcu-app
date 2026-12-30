"""Nights that close themselves — AE10's proposal E (#355), and since AU1 (#475) by their date.

A night left open is a night in everybody's list, and a link that still works.

**The rule:** every night closes at six the morning after its date — the time it was planned for,
or the day it was started when it was for that night — or after it was settled on, if that came
later. Its ``ended_at_utc`` is when it became due, not when it was noticed, and it keeps its
history.

**Computed when nights are read, not by a job.** The list, a night's page, an invite and anything
that changes a night run this first, so a night that is due is closed before anybody can act on it.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta

from sqlalchemy import ColumnElement, and_, func, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie_night import MovieNightSession
from src.services.movie_night.sessions import publish


def _morning_after(instant: ColumnElement[datetime]) -> ColumnElement[datetime]:
    """Six in London the morning after ``instant``, as naive UTC: `sessions.morning_after` in SQL.
    Two tests hold the two together, across both changes of the clocks."""
    in_london = func.timezone("Europe/London", func.timezone("UTC", instant))
    six_that_morning = func.date_trunc("day", in_london - timedelta(hours=6)) + timedelta(
        days=1, hours=6
    )
    return func.timezone("UTC", func.timezone("Europe/London", six_that_morning))


#: When a night closes by itself: the morning after its date, or after it was settled on if that
#: came later (``greatest`` ignores a null). `sessions.the_evening` says the same of a settled one.
evening_gone_at = _morning_after(
    func.greatest(
        func.coalesce(MovieNightSession.planned_start_utc, MovieNightSession.created_at),
        MovieNightSession.settled_at_utc,
    )
)


def is_due(now: datetime) -> ColumnElement[bool]:
    """An open night that is due to close by itself. A read that leaves nights as they are, as
    Home's does (AL3, #422), leaves these out; everything else closes them."""
    return and_(MovieNightSession.status == "open", evening_gone_at <= now)


async def close_due(db: AsyncSession, *, now: datetime | None = None) -> list[uuid.UUID]:
    """Close every open night that is due, and say so to anybody watching one. The caller
    commits. Returns the nights closed."""
    closed = list(
        (
            await db.execute(
                update(MovieNightSession)
                .where(is_due(now or utcnow()))
                .values(status="ended", ended_at_utc=evening_gone_at)
                .returning(MovieNightSession.id)
                .execution_options(synchronize_session="fetch")
            )
        ).scalars()
    )
    for session_id in closed:
        await publish(db, session_id, "ended", {})
    return closed
