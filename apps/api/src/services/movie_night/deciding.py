"""Opening a night, finishing, not making it, settling on the film (AL4, #422), giving it a new
time, and ending it (AL5).

Each of these can change what everyone who is in agrees on, so each takes the night's row first
(`sessions.hold`) and works it out again after (`sessions.take_stock`), as picking does. The caller
commits, then delivers what was written for people's phones.

**Settling is the only thing that closes the picking.** A match used to be the end of it: "That's
tonight sorted", with four films agreed on and nobody having said which.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie_night import MovieNightParticipant, MovieNightSession, MovieNightSuggestion
from src.models.notification import SUPPRESSED_WITHDRAWN, Notification, NotificationStatus
from src.models.profile import Profile
from src.services.movie_night.agreement import agreed_films, closest_films
from src.services.movie_night.inviting import about_the_films, with_the_time
from src.services.movie_night.presence import progress, stamp_seen
from src.services.movie_night.sessions import (
    NightRefused,
    clock,
    day_words,
    everyone_done,
    film_face,
    hold,
    invite_key,
    publish,
    refuse_if_over,
    refuse_if_settled,
    take_stock,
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
    """This person has the night open. The first time, they are in: a match needs them from then
    on, so it is worked out again, and the others' pages are told. The caller commits.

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
    if looked_before is not None or session.status != "open":
        await stamp_seen(db, session_id=session.id, user_id=user.id, now=now)
        return
    await hold(db, session)
    await stamp_seen(db, session_id=session.id, user_id=user.id, now=now)
    await publish(db, session.id, "people", {})
    if session.status == "open":
        await take_stock(db, session=session, now=now, actor=user.id)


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


async def finish(
    db: AsyncSession,
    *,
    session: MovieNightSession,
    user: Profile,
    done: bool,
    waiting_for: uuid.UUID | None = None,
    now: datetime | None = None,
) -> None:
    """ "I'm done", and "Pick more", which takes it back. Finishing is taking part, so somebody who
    could not make it can.

    ``waiting_for``: somebody who opened the night and went quiet, whom this person has finished
    and is waiting for (the review's "carry on without someone"). Saying so finishes for them, so
    one person who wandered off does not hold up the rest; their picks count as they stand, and
    they can pick more whenever they come back. Never while they have it open.
    """
    now = now or utcnow()
    await hold(db, session)
    refuse_if_settled(session)
    people = await progress(db, session)
    whose = user.id
    if waiting_for is not None and waiting_for != user.id:
        other = people.get(waiting_for)
        if other is None or not other.is_in:
            raise NightRefused("They are not in this movie night")
        if not done or not people[user.id].is_done:
            raise NightRefused("Finish picking yourself first")
        if other.choosing_now(now):
            raise NightRefused("They are choosing now")
        whose = waiting_for
    part = people[whose]
    if part.is_in and (part.done_at is not None) == done:
        return
    await _say(db, session, whose, done_at_utc=now if done else None, cant_make_it_at_utc=None)
    await publish(db, session.id, "people", {})
    await take_stock(db, session=session, now=now, actor=user.id)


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
    """ "Can't make it", and taking it back. Their picks are kept, and count again if they can.

    Whoever started the night is told: they asked. When that is who can't, or they can't either,
    everyone else who is in is. One push says what it came to: if the rest now agree on a film, or
    have all finished, that is the push they get. Taking it back is told to whoever heard the first
    thing; one still waiting for their quiet hours to end is withdrawn instead.
    """
    now = now or utcnow()
    await hold(db, session)
    refuse_if_over(session)
    before = await progress(db, session)
    if (before[user.id].cant_make_it_at is None) == can:
        return
    await _say(db, session, user.id, cant_make_it_at_utc=None if can else now)
    await publish(db, session.id, "people", {})
    stock = await take_stock(
        db, session=session, now=now, actor=user.id, left=None if can else user.display_name
    )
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
    others = {person: part for person, part in people.items() if person != user.id}
    who = [person for person, part in others.items() if part.is_in]
    whom = [session.created_by] if session.created_by in who else who
    names = {
        person: name
        for person, name in (
            await db.execute(select(Profile.id, Profile.display_name).where(Profile.id.in_(people)))
        ).tuples()
    }
    for person in whom:
        if person in stock.told:
            continue
        still = [names[other] for other in who if other != person]
        waiting_on = [
            names[other]
            for other, part in others.items()
            if other != person and not part.is_in and part.cant_make_it_at is None
        ]
        if still:
            body = f"{_names(still)} {'is' if len(still) == 1 else 'are'} still in."
        elif waiting_on:
            opened_it = "hasn't" if len(waiting_on) == 1 else "haven't"
            body = f"{_names(waiting_on)} {opened_it} opened it yet."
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


async def settle(
    db: AsyncSession,
    *,
    session: MovieNightSession,
    user: Profile,
    suggestion_id: uuid.UUID,
    now: datetime | None = None,
) -> None:
    """ "Watch this tonight": this is the film. Picking closes, and everyone else who is in is
    told, once.

    Only a film everyone who is in has picked, or, once they have all finished with none, one of
    the closest: the films the page offers. Read with the night held, so a pick taken back at the
    same moment, or somebody else settling first, gives one answer.
    """
    now = now or utcnow()
    await hold(db, session)
    refuse_if_over(session)
    if session.settled_suggestion_id == suggestion_id:
        # A second tap, or two people on the same film.
        return
    if session.settled_suggestion_id is not None:
        film = await db.get(MovieNightSuggestion, session.settled_suggestion_id)
        title = (await film_face(db, film))[0] if film is not None else "another film"
        raise NightRefused(f"Somebody has just settled on {title}")
    people = await progress(db, session)
    if not people[user.id].is_in:
        raise NightRefused("Say you can make it first")
    who = [person for person, part in people.items() if part.is_in]
    offered = {
        found.film.id: found.film
        for found in await agreed_films(db, session_id=session.id, who=who)
    }
    if not offered and everyone_done(people):
        offered = {
            film.id: film for film, _ in await closest_films(db, session_id=session.id, who=who)
        }
    if suggestion_id not in offered:
        raise NightRefused("Somebody has changed their picks, so that film is not agreed any more")

    session.settled_suggestion_id = suggestion_id
    session.settled_at_utc = now
    session.settled_by = user.id
    session.matched_suggestion_id = suggestion_id
    await db.flush()
    await publish(db, session.id, "settled", {})

    title = (await film_face(db, offered[suggestion_id]))[0]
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
            body=f"{user.display_name} settled on it, so picking is closed.",
            key=f"{settled_key(session.id, suggestion_id)}{now.timestamp():.3f}:{person}",
            now=now,
        )


async def choose_another(
    db: AsyncSession, *, session: MovieNightSession, user: Profile, now: datetime | None = None
) -> None:
    """ "Choose another film": picking opens again, with everyone's picks as they were. Nobody is
    told until a film is settled on again, and what is still waiting to tell them of this one is
    withdrawn. Not once it has been logged as watched."""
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
    await withdraw(db, session.id, f"{SETTLED}:{session.id}:")
    await publish(db, session.id, "settled", {})
    await take_stock(db, session=session, now=now, actor=user.id)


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
    await take_stock(db, session=session, now=now, actor=user.id)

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
