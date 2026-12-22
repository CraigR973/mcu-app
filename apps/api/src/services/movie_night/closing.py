"""Nights that close themselves — AE10's proposal E (#355), since AL5 (#422) the settled ones, and
since AO1 (#434) every other night somebody picked on.

Seven of the 11 nights since 10 Sep never had a vote, and the open 6 Nov one had never been
opened: a night left open is a night in everybody's list, and a link that still works. The other
four were picked on, never settled, and ended by hand 3 to 14 days later.

**The rule:** an open night with no votes closes ``UNTOUCHED_FOR`` after it started, or after
its planned start when it has one. **One whose film is settled closes at six the next morning**:
there was nothing left to do on it but watch the film, and from then Home asks whether they did
(`diary.py`). **One somebody voted on, with no film settled, closes at six the morning after its
evening** (AO1): the morning after its planned start, or its last vote if that came later; then
Home asks which film it was, if any (`diary.py`). Its ``ended_at_utc`` is when it became due, not
when it was noticed, and its suggestions stay: a closed night keeps its history.

**Computed when nights are read, not by a job.** The sketch asked for no new scheduled job;
the list, a night's page, an invite and anything that changes a night run this first, so a
night that is due is closed before anybody can act on it.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta

from sqlalchemy import ColumnElement, and_, case, exists, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie_night import MovieNightSession, MovieNightVote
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

#: When anybody last voted on a night, picking or passing; null for a night nobody touched.
last_vote_at = (
    select(func.max(MovieNightVote.created_at_utc))
    .where(MovieNightVote.session_id == MovieNightSession.id)
    .correlate(MovieNightSession)
    .scalar_subquery()
)

#: AO1 (#434): the morning after a night somebody voted on, with no film settled: of the time
#: planned, or of the last vote if that came later. Null for a night nobody touched.
picked_evening_gone_at = _morning_after(
    func.greatest(last_vote_at, MovieNightSession.planned_start_utc)
)

_touched = exists(
    select(MovieNightVote.id).where(MovieNightVote.session_id == MovieNightSession.id)
)

#: When a night closes by itself.
_closes_at = case(
    (_settled, evening_gone_at),
    (_touched, picked_evening_gone_at),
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
