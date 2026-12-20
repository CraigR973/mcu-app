"""Each person's part in a night: whether they are in, how far they have got, and who is choosing
now — AE10's proposal C (#355), and who is in since AL4 (#422).

**You are in once you start a night, open it or pick, and out when you say you can't make it.** A
match needs everyone who is in, at least two of them, and nobody else: until AL4 it needed everyone
who had been asked, so one person who never looked stopped everyone else's.

**A count, never the films.** "3 picked, choosing now" says how far somebody has got and nothing
about which films: the others' picks stay hidden until a match, or until everyone who is in has
finished (#157, #422). The live "vote" event names no film for the same reason
(`sessions.record_vote`).

**"Choosing now" is read from the database, not from the live connection.** A phone's event
stream drops and reconnects often, and a count of open streams would flicker with it. The
night's own reads, votes and suggestions stamp ``last_seen_utc``, the night page reads the
session again every minute while it is on screen, and a stamp within ``CHOOSING_NOW`` is
"choosing now".
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie_night import MovieNightParticipant, MovieNightSession, MovieNightVote

CHOOSING_NOW = timedelta(minutes=5)


@dataclass(frozen=True)
class Progress:
    """One person on one night: how many films they have picked, when they last had it open, and
    what they have said about it."""

    added: int = 0
    last_seen: datetime | None = None
    started: bool = False
    done_at: datetime | None = None
    cant_make_it_at: datetime | None = None
    #: The day after (AL5): whether they watched it, whose answer that was, and the viewing it
    #: wrote (`diary.py`).
    watched: bool | None = None
    watched_said_by: uuid.UUID | None = None
    viewing_id: uuid.UUID | None = None

    @property
    def is_in(self) -> bool:
        """Whether a match needs this person."""
        looked = self.started or self.last_seen is not None or self.added > 0
        return looked and self.cant_make_it_at is None

    @property
    def is_done(self) -> bool:
        return self.is_in and self.done_at is not None

    def choosing_now(self, now: datetime) -> bool:
        return (
            self.is_in
            and self.done_at is None
            and self.last_seen is not None
            and now - self.last_seen <= CHOOSING_NOW
        )


async def stamp_seen(
    db: AsyncSession, *, session_id: uuid.UUID, user_id: uuid.UUID, now: datetime | None = None
) -> None:
    """This person has the night open. The caller commits."""
    await db.execute(
        update(MovieNightParticipant)
        .where(
            MovieNightParticipant.session_id == session_id,
            MovieNightParticipant.user_id == user_id,
        )
        .values(last_seen_utc=now or utcnow())
    )


async def progress(db: AsyncSession, session: MovieNightSession) -> dict[uuid.UUID, Progress]:
    """Everyone on the night, in the order they joined, with their part in it."""
    # A comprehension, not `dict(result)`: a result has `keys()`, so `dict()` would read it
    # as a mapping of column names.
    added = {
        user_id: count
        for user_id, count in (
            await db.execute(
                select(MovieNightVote.user_id, func.count(MovieNightVote.id))
                .where(MovieNightVote.session_id == session.id, MovieNightVote.liked.is_(True))
                .group_by(MovieNightVote.user_id)
            )
        ).tuples()
    }
    # Columns, not rows: an answer read twice in one request is read again from the database.
    people = (
        await db.execute(
            select(
                MovieNightParticipant.user_id,
                MovieNightParticipant.last_seen_utc,
                MovieNightParticipant.done_at_utc,
                MovieNightParticipant.cant_make_it_at_utc,
                MovieNightParticipant.watched,
                MovieNightParticipant.watched_said_by,
                MovieNightParticipant.viewing_id,
            )
            .where(MovieNightParticipant.session_id == session.id)
            .order_by(MovieNightParticipant.joined_at_utc, MovieNightParticipant.user_id)
        )
    ).tuples()
    return {
        user_id: Progress(
            added=int(added.get(user_id, 0)),
            last_seen=last_seen,
            started=user_id == session.created_by,
            done_at=done_at,
            cant_make_it_at=cant_make_it_at,
            watched=watched,
            watched_said_by=said_by,
            viewing_id=viewing_id,
        )
        for user_id, last_seen, done_at, cant_make_it_at, watched, said_by, viewing_id in people
    }
