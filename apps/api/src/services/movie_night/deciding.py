"""Opening a night, not making it, choosing the film (AL4, #422; from the list since AT2, #474),
giving it a new time, and ending it (AL5).

Each change takes the night's row first (`sessions.hold`). The caller commits, then delivers what
was written for people's phones.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import ColumnElement, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie_list import MovieListFilm
from src.models.movie_night import MovieNightParticipant, MovieNightSession, MovieNightSuggestion
from src.models.notification import SUPPRESSED_WITHDRAWN, Notification, NotificationStatus
from src.models.profile import Profile
from src.services.movie_night.inviting import about_the_films, with_the_time
from src.services.movie_night.presence import progress, stamp_seen
from src.services.movie_night.sessions import (
    NightRefused,
    clock,
    day_words,
    film_face,
    hold,
    invite_key,
    publish,
    refuse_if_over,
    tell,
)

SETTLED = "movie-night-settled"
CANT_MAKE_IT = "movie-night-cant-make-it"
MOVED = "movie-night-moved"
REMINDER = "movie-night-reminder"
CALLED_OFF = "movie-night-called-off"


async def opened(
    db: AsyncSession, *, session: MovieNightSession, user: Profile, now: datetime | None = None
) -> None:
    """This person has the night open. The first time, the others' pages are told. The caller
    commits.

    A caller that goes on to change the night holds it before this: the night's row always comes
    before anybody's own.
    """
    now = now or utcnow()
    looked_before = await db.scalar(
        select(MovieNightParticipant.last_seen_utc).where(
            MovieNightParticipant.session_id == session.id,
            MovieNightParticipant.user_id == user.id,
        )
    )
    first = looked_before is None and session.status == "open"
    if first:
        await hold(db, session)
    await stamp_seen(db, session_id=session.id, user_id=user.id, now=now)
    if first:
        await publish(db, session.id, "people", {})


async def _say(
    db: AsyncSession, session: MovieNightSession, user_id: uuid.UUID, **said: datetime | None
) -> None:
    await db.execute(
        update(MovieNightParticipant)
        .where(
            MovieNightParticipant.session_id == session.id,
            MovieNightParticipant.user_id == user_id,
        )
        .values(**said)
        .execution_options(synchronize_session="fetch")
    )


def _names(people: list[str]) -> str:
    return people[0] if len(people) == 1 else f"{', '.join(people[:-1])} and {people[-1]}"


def _when(day: str) -> str:
    return day if day == "tonight" else f"on {day}"


async def cant_make_it(
    db: AsyncSession,
    *,
    session: MovieNightSession,
    user: Profile,
    can: bool,
    now: datetime | None = None,
) -> None:
    """ "Can't make it", and taking it back. Their upvotes stop ranking the night's list, and do
    again if they can.

    Whoever started the night is told: they asked. When that is who can't, or they can't either,
    everyone else who is coming is. Taking it back is told to whoever heard the first thing; one
    still waiting for their quiet hours to end is withdrawn instead.
    """
    now = now or utcnow()
    await hold(db, session)
    refuse_if_over(session)
    before = await progress(db, session)
    if (before[user.id].cant_make_it_at is None) == can:
        return
    await _say(db, session, user.id, cant_make_it_at_utc=None if can else now)
    await publish(db, session.id, "people", {})
    about = f"{CANT_MAKE_IT}:{session.id}:{user.id}:"
    key = f"{about}{'can' if can else 'cant'}:{now.timestamp():.3f}"
    if can:
        waiting = await withdraw(db, session.id, about)
        heard = {
            push.user_id
            for push in await pushes_about(db, session.id, about)
            if push.status == NotificationStatus.sent.value
        }
        for person in heard - waiting - {user.id}:
            await tell(
                db,
                session=session,
                user_id=person,
                title=f"{user.display_name} can make it after all",
                body=f"Back in for {day_words(session, now)}.",
                key=f"{key}:{person}",
                now=now,
            )
        return

    people = await progress(db, session)
    who = [person for person, part in people.items() if person != user.id and part.is_in]
    whom = [session.created_by] if session.created_by in who else who
    names = {
        person: name
        for person, name in (
            await db.execute(select(Profile.id, Profile.display_name).where(Profile.id.in_(people)))
        ).tuples()
    }
    for person in whom:
        still = [names[other] for other in who if other != person]
        if still:
            body = f"{_names(still)} {'is' if len(still) == 1 else 'are'} still in."
        else:
            body = "It's just you now. Tap to ask someone else."
        await tell(
            db,
            session=session,
            user_id=person,
            title=f"{user.display_name} can't make it {_when(day_words(session, now))}",
            body=body,
            key=f"{key}:{person}",
            now=now,
        )


async def pushes_about(db: AsyncSession, session_id: uuid.UUID, key: str) -> list[Notification]:
    """What the app has had to tell anybody about a night under ``key``, oldest first, without
    what was withdrawn before it went."""
    return list(
        await db.scalars(
            select(Notification)
            .where(
                Notification.url == f"/movie-night/{session_id}",
                Notification.dedupe_key.startswith(key, autoescape=True),
                Notification.suppressed_reason.is_distinct_from(SUPPRESSED_WITHDRAWN),
            )
            .order_by(Notification.created_at_utc, Notification.id)
            .execution_options(populate_existing=True)
        )
    )


async def withdraw(db: AsyncSession, session_id: uuid.UUID, key: str) -> set[uuid.UUID]:
    """Take back what is still waiting to be said under ``key``, because it is no longer so. Who
    it was for. One being sent at this moment is left to go."""
    waiting = list(
        await db.scalars(
            select(Notification)
            .where(
                Notification.url == f"/movie-night/{session_id}",
                Notification.dedupe_key.startswith(key, autoescape=True),
                Notification.status == NotificationStatus.queued.value,
            )
            .with_for_update(skip_locked=True)
        )
    )
    for push in waiting:
        push.status = NotificationStatus.suppressed.value
        push.suppressed_reason = SUPPRESSED_WITHDRAWN
    await db.flush()
    return {push.user_id for push in waiting}


def settled_key(session_id: uuid.UUID, suggestion_id: uuid.UUID) -> str:
    """The start of the key of every push that said this film was settled on."""
    return f"{SETTLED}:{session_id}:{suggestion_id}:"


async def _find_card(
    db: AsyncSession, session: MovieNightSession, film: MovieListFilm
) -> uuid.UUID | None:
    """The night's own card for a film on the list, if it has one."""
    named: list[ColumnElement[bool]] = []
    if film.movie_id is not None:
        named.append(MovieNightSuggestion.movie_id == film.movie_id)
    if film.tmdb_id is not None:
        named.append(MovieNightSuggestion.tmdb_id == film.tmdb_id)
    found: uuid.UUID | None = await db.scalar(
        select(MovieNightSuggestion.id)
        .where(MovieNightSuggestion.session_id == session.id, or_(*named))
        .order_by(MovieNightSuggestion.created_at_utc, MovieNightSuggestion.id)
        .limit(1)
    )
    return found


async def _card_for(db: AsyncSession, session: MovieNightSession, film: MovieListFilm) -> uuid.UUID:
    """A night keeps what it chose on a card of its own, so it reads the same after the list
    has moved on."""
    if (found := await _find_card(db, session, film)) is not None:
        return found
    card = MovieNightSuggestion(
        id=uuid.uuid4(),
        session_id=session.id,
        suggested_by=film.added_by,
        movie_id=film.movie_id,
        tmdb_id=None if film.movie_id is not None else film.tmdb_id,
        title=film.title,
        year=film.year,
        poster_path=film.poster_path,
        created_at_utc=utcnow(),
    )
    db.add(card)
    await db.flush()
    return card.id


async def settle(
    db: AsyncSession,
    *,
    session: MovieNightSession,
    user: Profile,
    film_id: uuid.UUID,
    now: datetime | None = None,
) -> None:
    """ "Watch this": this is the film. Everyone else who is coming is told, once. Any film on
    the list, chosen by anybody coming (AT2, #474). Read with the night held, so somebody else
    choosing at the same moment gives one answer.
    """
    now = now or utcnow()
    await hold(db, session)
    refuse_if_over(session)
    film = await db.get(MovieListFilm, film_id)
    if film is None or film.night_id != session.id:
        raise NightRefused("That film is not on the list")
    suggestion_id = await _find_card(db, session, film)
    if suggestion_id is not None and session.settled_suggestion_id == suggestion_id:
        # A second tap, or two people on the same film.
        return
    if session.settled_suggestion_id is not None:
        chosen = await db.get(MovieNightSuggestion, session.settled_suggestion_id)
        title = (await film_face(db, chosen))[0] if chosen is not None else "another film"
        raise NightRefused(f"Somebody has just settled on {title}")
    if suggestion_id is None:
        suggestion_id = await _card_for(db, session, film)
    people = await progress(db, session)
    if not people[user.id].is_in:
        raise NightRefused("Say you can make it first")
    who = [person for person, part in people.items() if part.is_in]

    session.settled_suggestion_id = suggestion_id
    session.settled_at_utc = now
    session.settled_by = user.id
    session.matched_suggestion_id = suggestion_id
    await db.flush()
    await publish(db, session.id, "settled", {})

    card = await db.get_one(MovieNightSuggestion, suggestion_id)
    title = (await film_face(db, card))[0]
    day = day_words(session, now)
    # The last film each person was told of: settled on again after a change of mind, it is not
    # told twice, and one settled on in between is put right.
    last = {
        push.user_id: push.dedupe_key or ""
        for push in await pushes_about(db, session.id, f"{SETTLED}:{session.id}:")
    }
    for person in who:
        if person == user.id or last.get(person, "").startswith(
            settled_key(session.id, suggestion_id)
        ):
            continue
        await tell(
            db,
            session=session,
            user_id=person,
            title=f"Tonight's film: {title}" if day == "tonight" else f"Film for {day}: {title}",
            body=f"{user.display_name} chose it.",
            key=f"{settled_key(session.id, suggestion_id)}{now.timestamp():.3f}:{person}",
            now=now,
        )


async def choose_another(
    db: AsyncSession, *, session: MovieNightSession, user: Profile, now: datetime | None = None
) -> None:
    """ "Choose another film": back to the list. Nobody is told until a film is chosen again,
    and what is still waiting to tell them of this one is withdrawn. Not once it has been logged as
    watched, on a night from before the app stopped asking."""
    now = now or utcnow()
    await hold(db, session)
    refuse_if_over(session)
    if session.settled_suggestion_id is None:
        return
    if session.logged_suggestion_id == session.settled_suggestion_id:
        raise NightRefused("That film has been logged as watched")
    session.settled_suggestion_id = None
    session.settled_at_utc = None
    session.settled_by = None
    session.matched_suggestion_id = None
    await withdraw(db, session.id, f"{SETTLED}:{session.id}:")
    await publish(db, session.id, "settled", {})


def moved_key(session_id: uuid.UUID) -> str:
    """The start of the key of every push that said this night has a new time."""
    return f"{MOVED}:{session_id}:"


def reminder_key(session_id: uuid.UUID) -> str:
    """The start of the key of every push that reminded somebody of this night on its day."""
    return f"{REMINDER}:{session_id}:"


async def move(
    db: AsyncSession,
    *,
    session: MovieNightSession,
    user: Profile,
    planned_start: datetime,
    now: datetime | None = None,
) -> None:
    """A new time for a night, or a first one for a night that had none. Whoever started it moves
    it; the route sees to that.

    **Everyone else on it is told, and asked again**, as a cinema trip does it (#345): "Can't make
    it" was said of the old time, so moving the night takes it back. What everyone has picked stays
    as it was, and so does a film settled on. Somebody whose invitation is still waiting to go has
    not heard of the night at all, so that says the new time instead.
    """
    now = now or utcnow()
    await hold(db, session)
    refuse_if_over(session)
    if planned_start <= now:
        raise NightRefused("Pick a time that is still to come")
    if planned_start == session.planned_start_utc:
        # A second tap.
        return
    session.planned_start_utc = planned_start
    await db.execute(
        update(MovieNightParticipant)
        .where(
            MovieNightParticipant.session_id == session.id,
            MovieNightParticipant.cant_make_it_at_utc.is_not(None),
        )
        .values(cant_make_it_at_utc=None)
        .execution_options(synchronize_session="fetch")
    )
    await db.flush()
    await publish(db, session.id, "moved", {})
    # What is still waiting to be said of the old time no longer holds. The film is said again.
    for outdated in (MOVED, SETTLED, CANT_MAKE_IT, REMINDER):
        await withdraw(db, session.id, f"{outdated}:{session.id}:")

    settled = (
        await db.get(MovieNightSuggestion, session.settled_suggestion_id)
        if session.settled_suggestion_id is not None
        else None
    )
    film = f" The film is {(await film_face(db, settled))[0]}." if settled is not None else ""
    for person in await progress(db, session):
        if person == user.id:
            continue
        asking = await db.scalar(
            select(Notification)
            .where(
                Notification.dedupe_key == invite_key(session.id, person),
                Notification.status == NotificationStatus.queued.value,
            )
            .with_for_update(skip_locked=True)
        )
        if asking is not None:
            asking.body = await with_the_time(
                db, person, await about_the_films(db, session), planned_start
            )
            continue
        await tell(
            db,
            session=session,
            user_id=person,
            title=f"Movie night moved to {day_words(session, now)}",
            body=f"{user.display_name} moved it to {clock(planned_start)}.{film} Can you make it?",
            key=f"{moved_key(session.id)}{now.timestamp():.3f}:{person}",
            now=now,
        )
    await db.flush()


async def end(
    db: AsyncSession, *, session: MovieNightSession, user: Profile, now: datetime | None = None
) -> None:
    """ "End it for everyone": nobody can pick or join any more. What was picked stays.

    What is still waiting to go out about it is withdrawn, so an invitation held until the morning
    does not ask somebody to a night that is over.

    **One still to come has been called off**, so everyone who could make it is told, as a
    cancelled cinema trip does (#345); somebody who has yet to hear of it at all is told nothing.
    Once its time has come, or when it never had one, ending it is no news.
    """
    now = now or utcnow()
    await hold(db, session)
    if session.status != "open":
        # A second tap, or two people at once.
        return
    session.status = "ended"
    session.ended_at_utc = now
    await db.flush()
    await publish(db, session.id, "ended", {})
    never_asked = await withdraw(db, session.id, invite_key(session.id))
    await withdraw(db, session.id, "")
    planned = session.planned_start_utc
    if planned is None or planned <= now:
        return

    settled = (
        await db.get(MovieNightSuggestion, session.settled_suggestion_id)
        if session.settled_suggestion_id is not None
        else None
    )
    film = f" The film was {(await film_face(db, settled))[0]}." if settled is not None else ""
    for person, part in (await progress(db, session)).items():
        if person == user.id or part.cant_make_it_at is not None:
            continue
        if person in never_asked and part.last_seen is None:
            continue
        await tell(
            db,
            session=session,
            user_id=person,
            title=f"{user.display_name} called off movie night",
            body=f"It was planned for {day_words(session, now)} at {clock(planned)}.{film}",
            key=f"{CALLED_OFF}:{session.id}:{person}",
            now=now,
        )
