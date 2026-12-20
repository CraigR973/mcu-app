"""Nights that close themselves — AE10's proposal E (#355), and since AL5 (#422) the settled ones.

Seven of the 11 nights since 10 Sep never had a vote, and the open 6 Nov one had never been
opened: a night left open is a night in everybody's list, and a link that still works.

**The rule:** an open night with no votes closes ``UNTOUCHED_FOR`` after it started, or after
its planned start when it has one. **One whose film is settled closes at six the next morning**:
there was nothing left to do on it but watch the film, and from then Home asks whether they did
(`diary.py`). Any other night somebody voted on stays open until somebody ends it. Its
``ended_at_utc`` is when it became due, not when it was noticed, and its suggestions stay: a
closed night keeps its history.

**Computed when nights are read, not by a job.** The sketch asked for no new scheduled job;
the list, a night's page, an invite and anything that changes a night run this first, so a
night that is due is closed before anybody can act on it.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta

from sqlalchemy import ColumnElement, and_, case, exists, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie_night import MovieNightSession, MovieNightVote
from src.services.movie_night.sessions import publish

UNTOUCHED_FOR = timedelta(days=2)

_settled = MovieNightSession.settled_at_utc.is_not(None)

#: Six in London the morning after a settled night, as naive UTC: `sessions.morning_after` in SQL,
#: of the time planned, or of when it was settled if that came later (``greatest`` ignores a null).
#: Two tests hold the two together, across both changes of the clocks.
_in_london = func.timezone(
    "Europe/London",
    func.timezone(
        "UTC", func.greatest(MovieNightSession.settled_at_utc, MovieNightSession.planned_start_utc)
    ),
)
_six_that_morning = func.date_trunc("day", _in_london - timedelta(hours=6)) + timedelta(
    days=1, hours=6
)
evening_gone_at = func.timezone("UTC", func.timezone("Europe/London", _six_that_morning))

#: When a night closes by itself.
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
    untouched = ~exists(
        select(MovieNightVote.id).where(MovieNightVote.session_id == MovieNightSession.id)
    )
    return and_(MovieNightSession.status == "open", or_(_settled, untouched), _closes_at <= now)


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
