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
from datetime import datetime
from typing import Literal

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
from src.services.movie_night.closing import is_due
from src.services.movie_night.presence import Progress, progress
from src.services.movie_night.sessions import (
    asked_by,
    everyone_done,
    film_face,
    invite_key,
    session_suggestions,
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
        films = await session_suggestions(db, session=night)
        settled = [film for film in films if film.id == night.settled_suggestion_id]
        posters = []
        for film in settled or films:
            poster = (await film_face(db, film))[2]
            if poster:
                posters.append(poster)
            if len(posters) == POSTERS:
                break
        invites.append(
            NightInvite(
                sessionId=night.id,
                fromName=asker,
                withNames=[name for name in await others_on(db, night.id, person) if name != asker],
                films=len(films),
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


def _state(
    night: MovieNightSession, people: dict[uuid.UUID, Progress], person: Profile
) -> Literal["choosing", "done", "match", "closest", "settled"]:
    if night.settled_suggestion_id is not None:
        return "settled"
    if night.matched_suggestion_id is not None:
        return "match"
    if everyone_done(people):
        return "closest"
    return "done" if people[person.id].is_done else "choosing"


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
    films = await db.scalar(
        select(func.count(MovieNightSuggestion.id)).where(
            MovieNightSuggestion.session_id == night.id
        )
    )
    people = await progress(db, night)
    return NightInProgress(
        sessionId=night.id,
        withNames=await others_on(db, night.id, person),
        films=films or 0,
        yourPicks=people[person.id].added,
        state=_state(night, people, person),
        matchTitle=await night_match(db, night),
        plannedStart=night.planned_start_utc,
        createdAt=night.created_at,
        others=len(nights) - 1,
    )
