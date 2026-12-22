"""Movie nights on Home — AL3 (#422, the review's findings 3 and 5).

An open night used to show on Home only when it had a planned start, so somebody asked to one
for that evening found nothing there unless the notification had reached them, and they had
tapped it. Now a night they were asked to is in Needs you until they open it, and from then, or
from when they start one, it is a night in progress until it ends. One planned for later is
Home's "Next movie night" (AC2, `routers/needs_you.next_screening`), once it has been opened. One
they have said they can't make is none of these (AL4).

The morning after a settled night it is neither: the app asks whether they watched the film (AL5,
`diary.py`), for a week, until the reader or somebody answering for everyone has said. Since AO1
(#434) the morning after a night nobody settled asks which of its films it was, if any, for as
long and by the same rules.

**Reads only.** A night nobody touched that is due to close (`closing.is_due`) is left out
rather than closed: opening Home is not a reason to write.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from datetime import datetime, timedelta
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
from src.schemas.movie_night import WatchChoice
from src.schemas.needs_you import DidYouWatch, NightInProgress, NightInvite
from src.services.movie_night.closing import evening_gone_at, is_due, picked_evening_gone_at
from src.services.movie_night.diary import (
    afterwards,
    for_themselves,
    still_to_choose,
    still_to_say,
    viewings_that_evening,
)
from src.services.movie_night.presence import Progress, progress
from src.services.movie_night.sessions import (
    asked_by,
    everyone_done,
    film_face,
    invite_key,
    session_suggestions,
    the_evening,
)

#: How many posters an invitation shows.
POSTERS = 3

#: How long Home goes on asking whether they watched it. The night's own page always does.
ASKED_FOR = timedelta(days=7)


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


async def watch_choices(db: AsyncSession, films: list[MovieNightSuggestion]) -> list[WatchChoice]:
    """The films a night nobody settled asks about, as a reader sees each (AO1, #434)."""
    choices = []
    for film in films:
        title, _, poster = await film_face(db, film)
        choices.append(
            WatchChoice(suggestionId=film.id, movieId=film.movie_id, title=title, posterPath=poster)
        )
    return choices


async def _names_of(db: AsyncSession, people: Iterable[uuid.UUID]) -> dict[uuid.UUID, str]:
    return {
        who: name
        for who, name in (
            await db.execute(
                select(Profile.id, Profile.display_name).where(Profile.id.in_(list(people)))
            )
        ).tuples()
    }


async def which_was_it(db: AsyncSession, person: Profile, now: datetime) -> list[DidYouWatch]:
    """AO1 (#434): nights nobody settled whose evening has gone, for ``person`` to say which film it
    was, if any, the newest first. Ended by hand or by themselves, or due to close: Home writes
    nothing, so it reads one due as it will be."""
    nights = (
        await db.scalars(
            select(MovieNightSession)
            .join(MovieNightParticipant, MovieNightParticipant.session_id == MovieNightSession.id)
            .where(
                MovieNightParticipant.user_id == person.id,
                MovieNightParticipant.watched.is_(None),
                MovieNightSession.settled_at_utc.is_(None),
                MovieNightSession.logged_at_utc.is_(None),
                picked_evening_gone_at.between(now - ASKED_FOR, now),
            )
            .order_by(picked_evening_gone_at.desc(), MovieNightSession.id)
        )
    ).all()
    asks = []
    for night in nights:
        people = await progress(db, night)
        after = await afterwards(db, night, people)
        if after is None or not still_to_choose(after, people, person.id, now):
            continue
        others = [who for who, part in people.items() if part.is_in and who != person.id]
        names = await _names_of(db, people)
        choices = await watch_choices(db, after.films)
        only = choices[0] if len(choices) == 1 else None
        asks.append(
            DidYouWatch(
                sessionId=night.id,
                movieId=only.movieId if only else None,
                title=" or ".join(choice.title for choice in choices),
                posterPath=choices[0].posterPath,
                day=after.day,
                plannedStart=night.planned_start_utc,
                withNames=[names[who] for who in others],
                watchedNames=[names[who] for who in others if who in after.diary],
                justYou=for_themselves(people, person.id, after.diary),
                choices=choices,
            )
        )
    return asks


async def did_you_watch(db: AsyncSession, person: Profile, now: datetime) -> list[DidYouWatch]:
    """Settled nights whose evening has gone, for ``person`` to say whether they watched the film,
    the newest first; since AO1 (#434), with the nights nobody settled among them."""
    asks = await _settled_asks(db, person, now) + await which_was_it(db, person, now)
    # Stable, so a day's settled nights keep their own order ahead of its unsettled ones.
    return sorted(asks, key=lambda ask: ask.day, reverse=True)


async def _settled_asks(db: AsyncSession, person: Profile, now: datetime) -> list[DidYouWatch]:
    """Settled nights whose evening has gone, for ``person`` to say whether they watched the film,
    the newest first."""
    nights = (
        await db.scalars(
            select(MovieNightSession)
            .join(MovieNightParticipant, MovieNightParticipant.session_id == MovieNightSession.id)
            .where(
                MovieNightParticipant.user_id == person.id,
                MovieNightParticipant.watched.is_(None),
                MovieNightSession.settled_at_utc.is_not(None),
                evening_gone_at.between(now - ASKED_FOR, now),
            )
            .order_by(evening_gone_at.desc(), MovieNightSession.id)
        )
    ).all()
    asks = []
    for night in nights:
        evening = the_evening(night)
        film = await db.get(MovieNightSuggestion, night.settled_suggestion_id)
        if evening is None or film is None:
            continue
        people = await progress(db, night)
        seen = await viewings_that_evening(db, film, people, evening[0])
        if not still_to_say(night, people, person.id, seen, now):
            continue
        others = [who for who, part in people.items() if part.is_in and who != person.id]
        names = {
            who: name
            for who, name in (
                await db.execute(
                    select(Profile.id, Profile.display_name).where(Profile.id.in_(people))
                )
            ).tuples()
        }
        title, _, poster = await film_face(db, film)
        asks.append(
            DidYouWatch(
                sessionId=night.id,
                movieId=film.movie_id,
                title=title,
                posterPath=poster,
                day=evening[0],
                plannedStart=night.planned_start_utc,
                withNames=[names[who] for who in others],
                watchedNames=[names[who] for who in others if people[who].watched or who in seen],
                justYou=for_themselves(people, person.id, seen),
            )
        )
    return asks
