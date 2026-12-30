"""What the push that asks somebody to a night says — Batch V3, and in the app's one word for it,
pick, since AL2 (#422).

Written as they are asked, and written again if the night is given a new time before it has gone
(`deciding.move`, AL5).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.movie_night import MovieNightSession, MovieNightSuggestion
from src.models.notification import NotificationPreference
from src.services.movie_list import OnList, standing_votes
from src.services.movie_night.sessions import film_face


def invite_body(films: int, settled_on: str | None = None) -> str:
    """How many films are on the list; once one is settled on there is nothing to pick, and
    it names it (AL4)."""
    if settled_on is not None:
        return f"The film is {settled_on}. Tap to open it."
    if films == 0:
        return "Tap to open it."
    return f"{films} film{'' if films == 1 else 's'} on the list. Tap to open it."


async def about_the_films(db: AsyncSession, session: MovieNightSession) -> str:
    """``invite_body`` for this night as it stands."""
    settled = (
        await db.get(MovieNightSuggestion, session.settled_suggestion_id)
        if session.settled_suggestion_id is not None
        else None
    )
    return invite_body(
        len({film.id for film, _, _, _ in await standing_votes(db, OnList(night_id=session.id))}),
        (await film_face(db, settled))[0] if settled is not None else None,
    )


async def with_the_time(
    db: AsyncSession, user_id: uuid.UUID, body: str, planned: datetime | None
) -> str:
    """The same, after when it is for, in this person's own timezone."""
    if planned is None:
        return body
    timezone = (
        await db.execute(
            select(NotificationPreference.quiet_hours_timezone).where(
                NotificationPreference.user_id == user_id
            )
        )
    ).scalar_one_or_none()
    try:
        zone = ZoneInfo(timezone or "Europe/London")
    except (ZoneInfoNotFoundError, ValueError):
        zone = ZoneInfo("Europe/London")
    local = planned.replace(tzinfo=UTC).astimezone(zone)
    return f"Planned for {local.day} {local:%b %Y at %H:%M %Z}. {body}"
