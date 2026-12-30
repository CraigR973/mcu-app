"""Nights that close themselves — AE10's proposal E (#355), and since AL5 (#422) the settled ones.

A night left open is a night in everybody's list, and a link that still works.

**The rule:** a night whose film is chosen closes at six the next morning; any other closes
``UNTOUCHED_FOR`` after its planned start, or after it was started when it has none. Its
``ended_at_utc`` is when it became due, not when it was noticed, and it keeps its history.

**Computed when nights are read, not by a job.** The list, a night's page, an invite and anything
that changes a night run this first, so a night that is due is closed before anybody can act on it.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta

from sqlalchemy import ColumnElement, and_, case, func, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie_night import MovieNightSession
from src.services.movie_night.sessions import publish

UNTOUCHED_FOR = timedelta(days=2)

_settled = MovieNightSession.settled_at_utc.is_not(None)


def _morning_after(instant: ColumnElement[datetime]) -> ColumnElement[datetime]:
    """Six in London the morning after ``instant``, as naive UTC: `sessions.morning_after` in SQL.
    Two tests hold the two together, across both changes of the clocks."""
    in_london = func.timezone("Europe/London", func.timezone("UTC", instant))
    six_that_morning = func.date_trunc("day", in_london - timedelta(hours=6)) + timedelta(
        days=1, hours=6
    )
    return func.timezone("UTC", func.timezone("Europe/London", six_that_morning))


#: The morning after a settled night: of the time planned, or of when it was settled if that came
#: later (``greatest`` ignores a null).
evening_gone_at = _morning_after(
    func.greatest(MovieNightSession.settled_at_utc, MovieNightSession.planned_start_utc)
)

#: When a night closes by itself: the morning after once its film is chosen, and otherwise two
#: days after its planned time, or after it was started.
_closes_at = case(
    (_settled, evening_gone_at),
    (
        MovieNightSession.planned_start_utc.is_not(None),
        MovieNightSession.planned_start_utc + UNTOUCHED_FOR,
    ),
    else_=MovieNightSession.created_at + UNTOUCHED_FOR,
)


def is_due(now: datetime) -> ColumnElement[bool]:
    """An open night that is due to close by itself. A read that leaves nights as they are, as
    Home's does (AL3, #422), leaves these out; everything else closes them."""
    return and_(MovieNightSession.status == "open", _closes_at <= now)


async def close_due(db: AsyncSession, *, now: datetime | None = None) -> list[uuid.UUID]:
    """Close every open night that is due, and say so to anybody watching one. The caller
    commits. Returns the nights closed."""
    closed = list(
        (
            await db.execute(
                update(MovieNightSession)
                .where(is_due(now or utcnow()))
                .values(status="ended", ended_at_utc=_closes_at)
                .returning(MovieNightSession.id)
                .execution_options(synchronize_session="fetch")
            )
        ).scalars()
    )
    for session_id in closed:
        await publish(db, session_id, "ended", {})
    return closed
