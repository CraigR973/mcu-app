"""Movie nights on Home — AL3 (#422, the review's findings 3 and 5).

An open night used to show on Home only when it had a planned start, so somebody asked to one
for that evening found nothing there unless the notification had reached them, and they had
tapped it. Now a night they were asked to is in Needs you until they open it, and from then, or
from when they start one, it is a night in progress until it ends. One planned for later is
Home's "Next movie night" (AC2, `routers/needs_you.next_screening`), once it has been opened. One
they have said they can't make is none of these (AL4).

A night is not followed up the morning after: viewings are logged on Letterboxd and read from
there (AT1, #474), so the app no longer asks whether anybody watched.

**Reads only.** A night nobody touched that is due to close (`closing.is_due`) is left out
rather than closed: opening Home is not a reason to write.
"""

from __future__ import annotations

import uuid
from collections import Counter
from datetime import datetime

from sqlalchemy import ColumnElement, Select, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.movie_night import (
    MovieNightParticipant,
    MovieNightSession,
    MovieNightSuggestion,
)
from src.models.notification import Notification
from src.models.profile import Profile
from src.schemas.needs_you import NightInProgress, NightInvite
from src.services.movie_list import OnList, standing_votes, unvoted
from src.services.movie_night.closing import is_due
from src.services.movie_night.sessions import (
    asked_by,
    film_face,
    invite_key,
)

#: How many posters an invitation shows.
POSTERS = 3


def not_opened(person: Profile) -> ColumnElement[bool]:
    """A night ``person`` was asked to and has not opened. Whoever started one has seen it."""
    return and_(
        MovieNightParticipant.last_seen_utc.is_(None), MovieNightSession.created_by != person.id
    )


def open_nights(person: Profile, now: datetime) -> Select[tuple[MovieNightSession]]:
    """The open nights ``person`` is on, without any that is due to close, or that they can't
    make."""
    return (
        select(MovieNightSession)
        .join(MovieNightParticipant, MovieNightParticipant.session_id == MovieNightSession.id)
        .where(
            MovieNightParticipant.user_id == person.id,
            MovieNightParticipant.cant_make_it_at_utc.is_(None),
            MovieNightSession.status == "open",
            ~is_due(now),
        )
    )


async def others_on(db: AsyncSession, session_id: uuid.UUID, person: Profile) -> list[str]:
    """Everyone else on a night who has not said they can't make it, by name, in the order they
    joined."""
    return list(
        (
            await db.scalars(
                select(Profile.display_name)
                .join(MovieNightParticipant, MovieNightParticipant.user_id == Profile.id)
                .where(
                    MovieNightParticipant.session_id == session_id,
                    MovieNightParticipant.cant_make_it_at_utc.is_(None),
                    Profile.id != person.id,
                )
                .order_by(MovieNightParticipant.joined_at_utc, Profile.display_name)
            )
        ).all()
    )


async def _on_the_list(db: AsyncSession, night_id: uuid.UUID) -> tuple[int, list[str]]:
    """How many films are on the night's list, and the posters of the most upvoted."""
    films: dict[uuid.UUID, str | None] = {}
    votes: Counter[uuid.UUID] = Counter()
    latest: dict[uuid.UUID, datetime] = {}
    on = OnList(night_id=night_id)
    for film, _, _, voted_at in await standing_votes(db, on):
        films[film.id] = film.poster_path
        votes[film.id] += 1
        latest[film.id] = max(latest.get(film.id, voted_at), voted_at)
    for film in await unvoted(db, on):
        films[film.id] = film.poster_path
        latest[film.id] = film.created_at_utc
    # As the list itself orders them: most upvoted, then the newest upvote.
    ranked = sorted(films, key=lambda film_id: (votes[film_id], latest[film_id]), reverse=True)
    posters = [poster for film_id in ranked if (poster := films[film_id])]
    return len(films), posters[:POSTERS]


async def night_match(db: AsyncSession, night: MovieNightSession) -> str | None:
    """The film a night has settled on, or else matched on, by its title."""
    if night.matched_suggestion_id is None:
        return None
    suggestion = await db.get(MovieNightSuggestion, night.matched_suggestion_id)
    return (await film_face(db, suggestion))[0] if suggestion is not None else None


async def night_invites(db: AsyncSession, person: Profile, now: datetime) -> list[NightInvite]:
    """Open nights ``person`` was asked to and has not opened: those for today first, the newest
    at the top, then the planned ones, soonest first."""
    nights = (await db.scalars(open_nights(person, now).where(not_opened(person)))).all()
    invites = []
    for night in sorted(
        nights,
        key=lambda n: (
            (1, n.planned_start_utc.timestamp(), str(n.id))
            if n.planned_start_utc is not None
            else (0, -n.created_at.timestamp(), str(n.id))
        ),
    ):
        ask = await db.scalar(
            select(Notification.title).where(
                Notification.dedupe_key == invite_key(night.id, person.id)
            )
        )
        starter = await db.get(Profile, night.created_by)
        asker = (asked_by(ask) if ask else None) or (starter.display_name if starter else "Someone")
        films, posters = await _on_the_list(db, night.id)
        if night.settled_suggestion_id is not None:
            chosen = await db.get_one(MovieNightSuggestion, night.settled_suggestion_id)
            poster = (await film_face(db, chosen))[2]
            posters = [poster] if poster else []
        invites.append(
            NightInvite(
                sessionId=night.id,
                fromName=asker,
                withNames=[name for name in await others_on(db, night.id, person) if name != asker],
                films=films,
                posters=posters,
                plannedStart=night.planned_start_utc,
                createdAt=night.created_at,
                # A match is not theirs to know yet: they may still pick (AL4).
                settledOn=(
                    await night_match(db, night)
                    if night.settled_suggestion_id is not None
                    else None
                ),
            )
        )
    return invites


async def night_in_progress(
    db: AsyncSession, person: Profile, now: datetime
) -> NightInProgress | None:
    """The newest open night ``person`` started or has opened, whose planned time, if it has one,
    has come."""
    nights = (
        await db.scalars(
            open_nights(person, now)
            .where(
                ~not_opened(person),
                or_(
                    MovieNightSession.planned_start_utc.is_(None),
                    MovieNightSession.planned_start_utc <= now,
                ),
            )
            .order_by(
                func.coalesce(
                    MovieNightSession.planned_start_utc, MovieNightSession.created_at
                ).desc(),
                MovieNightSession.id,
            )
        )
    ).all()
    if not nights:
        return None
    night = nights[0]
    films, _ = await _on_the_list(db, night.id)
    return NightInProgress(
        sessionId=night.id,
        withNames=await others_on(db, night.id, person),
        films=films,
        state="settled" if night.settled_suggestion_id is not None else "choosing",
        matchTitle=await night_match(db, night),
        plannedStart=night.planned_start_utc,
        createdAt=night.created_at,
        others=len(nights) - 1,
    )
