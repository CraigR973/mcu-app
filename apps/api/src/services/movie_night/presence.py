"""Each person's part in a night: whether they are coming, and when they last had it open.

**Asked is coming until they say they can't** (AT2, #474).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie_night import MovieNightParticipant, MovieNightSession


@dataclass(frozen=True)
class Progress:
    """One person on one night: when they last had it open, and whether they are coming."""

    last_seen: datetime | None = None
    cant_make_it_at: datetime | None = None

    @property
    def is_in(self) -> bool:
        """Coming: asked is coming until they say they can't."""
        return self.cant_make_it_at is None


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
    # Columns, not rows: an answer read twice in one request is read again from the database.
    people = (
        await db.execute(
            select(
                MovieNightParticipant.user_id,
                MovieNightParticipant.last_seen_utc,
                MovieNightParticipant.cant_make_it_at_utc,
            )
            .where(MovieNightParticipant.session_id == session.id)
            .order_by(MovieNightParticipant.joined_at_utc, MovieNightParticipant.user_id)
        )
    ).tuples()
    return {
        user_id: Progress(last_seen=last_seen, cant_make_it_at=cant_make_it_at)
        for user_id, last_seen, cant_make_it_at in people
    }
