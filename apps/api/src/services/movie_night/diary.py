"""The day after: "Did you watch it?" — AL5 (#422), on AE10's "Log it for both of us" (#355).

The match used to log the film: its main button wrote that day into everyone's diary before
anybody had watched a thing. **Now the app asks, from six the morning after a settled night**, on
the Home of everyone who was in (`home.did_you_watch`) and on the night's own page, and nothing is
logged unless somebody says so.

**Somebody answers for everyone, or for themselves.** "Yes, log it for us both" and "We didn't"
speak for everyone who was in and has not said. "Just me" is only for whoever says it, so each of
the others is then asked about themselves: nobody's diary loses a film because somebody else spoke
for themselves alone. The first answer stands; two at once still make one, as the night's row is
held while it is written.

**Dated the evening it was for**, whenever it is answered.

**Taken back exactly.** Each person's row keeps whose answer it was and which viewing it wrote, so
an undo removes those viewings and no others: not one its owner has since rated, or Letterboxd has
matched, which is theirs by then. Somebody who was spoken for can take back what was said of them.

**Merged with Letterboxd, not doubled, whichever comes first.** A diary is read from Letterboxd
each morning, so it may already have the film by the time Home would ask. Somebody with a viewing of
it within a day of the evening is not asked (#407: what a rule can settle is not put to anybody),
and an answer for everyone writes them no second one. One that comes in afterwards is given to the
viewing logged here (`services/letterboxd/importer.claim_app_viewing`).

**A film nobody owns gets its row, with no copy**, as the Letterboxd sync already does for a
film it does not know (#269): a rented film is still watched, and a viewing needs a film to
hang on.
"""

from __future__ import annotations

import uuid
from collections.abc import Container, Iterable
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import exists, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie import Movie
from src.models.movie_night import MovieNightParticipant, MovieNightSession, MovieNightSuggestion
from src.models.profile import Profile
from src.models.watch_log import WatchLog
from src.services.letterboxd.importer import APP_VIEWING_WINDOW_DAYS
from src.services.movie_night.presence import Progress, progress
from src.services.movie_night.sessions import (
    NightRefused,
    called_off,
    hold,
    publish,
    the_evening,
)

LONDON = ZoneInfo("Europe/London")


class FilmInTrash(Exception):
    """The film is in the Trash: logging it would bring it back, which is a decision for the
    Trash, not for a movie night."""


def london_day(now: datetime) -> date:
    """The day it is in London at ``now`` (naive UTC)."""
    return now.replace(tzinfo=UTC).astimezone(LONDON).date()


async def film_row(db: AsyncSession, suggestion: MovieNightSuggestion) -> Movie | None:
    """The film row a suggestion is of, in the Trash or not. A film suggested from TMDB has one if
    it has been bought or watched since: `movies.tmdb_id` is unique."""
    if suggestion.movie_id is not None:
        return await db.get(Movie, suggestion.movie_id)
    return (
        await db.scalars(select(Movie).where(Movie.tmdb_id == suggestion.tmdb_id))
    ).one_or_none()


async def film_to_log(db: AsyncSession, suggestion: MovieNightSuggestion) -> Movie:
    """The film row a viewing of this suggestion hangs on, made now if there is none."""
    movie = await film_row(db, suggestion)
    if (movie is None and suggestion.movie_id is not None) or (
        movie is not None and movie.deleted_at is not None
    ):
        raise FilmInTrash("That film is in the Trash")
    if movie is not None:
        return movie
    movie = Movie(
        id=uuid.uuid4(),
        tmdb_id=suggestion.tmdb_id,
        title=suggestion.title,
        original_title=suggestion.title,
        year=suggestion.year,
        poster_path=suggestion.poster_path,
        overview=suggestion.overview,
        runtime_minutes=suggestion.runtime_minutes,
        imdb_id=suggestion.imdb_id,
        media_type="film",
    )
    db.add(movie)
    await db.flush()
    return movie


async def viewings_that_evening(
    db: AsyncSession, film: MovieNightSuggestion, people: Iterable[uuid.UUID], day: date
) -> dict[uuid.UUID, WatchLog]:
    """The viewing of this film each person's diary has for that evening, however it got there:
    within a day of it, the closest date first, as the Letterboxd import matches the two."""
    movie = await film_row(db, film)
    if movie is None:
        return {}
    window = timedelta(days=APP_VIEWING_WINDOW_DAYS)
    near = list(
        await db.scalars(
            select(WatchLog).where(
                WatchLog.user_id.in_(list(people)),
                WatchLog.movie_id == movie.id,
                WatchLog.deleted_at.is_(None),
                WatchLog.watched_at.between(day - window, day + window),
            )
        )
    )
    # The closest last, so that it is the one kept.
    near.sort(key=lambda seen: (-abs((seen.watched_at - day).days), seen.created_at, seen.id))
    return {viewing.user_id: viewing for viewing in near}


def spoke_for_everyone(session: MovieNightSession, people: dict[uuid.UUID, Progress]) -> bool:
    """Logged before AL5, by a button that wrote a viewing for everyone who was in."""
    return session.logged_at_utc is not None and all(
        part.watched is None for part in people.values()
    )


def still_to_say(
    session: MovieNightSession,
    people: dict[uuid.UUID, Progress],
    person: uuid.UUID,
    seen: Container[uuid.UUID],
    now: datetime,
) -> bool:
    """Whether the question is this person's to answer: the evening of a settled night has gone,
    they were in, neither they nor anybody answering for everyone has said, and their diary does
    not already have it (``seen``)."""
    evening = the_evening(session)
    part = people.get(person, Progress())
    return (
        evening is not None
        and evening[1] <= now
        and part.is_in
        and part.watched is None
        and person not in seen
        and not spoke_for_everyone(session, people)
    )


def for_themselves(
    people: dict[uuid.UUID, Progress], person: uuid.UUID, seen: Container[uuid.UUID]
) -> bool:
    """Whether this person answers only for themselves: nobody else was in, or somebody else has
    already said, or has it in their diary."""
    others = [who for who, part in people.items() if part.is_in and who != person]
    return not others or any(people[who].watched is not None or who in seen for who in others)


async def _already_said(db: AsyncSession, part: Progress, user: Profile, watched: bool) -> None:
    """Refuse an answer that goes against the one there is. The same one again changes nothing."""
    said = part.watched is not False
    if said == watched:
        return
    if part.watched_said_by == user.id:
        raise NightRefused("You have already said. Undo that first")
    by = await db.get(Profile, part.watched_said_by) if part.watched_said_by else None
    who = by.display_name if by is not None else "Somebody"
    raise NightRefused(
        f"{who} has already logged it for you"
        if said
        else f"{who} has already said you didn't watch it"
    )


async def say_watched(
    db: AsyncSession,
    *,
    session: MovieNightSession,
    user: Profile,
    watched: bool,
    everyone: bool,
    now: datetime | None = None,
) -> None:
    """Whether the film settled on was watched, for everyone who was in and has not said, or for
    ``user`` alone. The caller commits."""
    now = now or utcnow()
    await hold(db, session)
    evening = the_evening(session)
    film = (
        await db.get(MovieNightSuggestion, session.settled_suggestion_id)
        if session.settled_suggestion_id is not None
        else None
    )
    if called_off(session):
        raise NightRefused("That movie night was called off")
    if evening is None or film is None:
        raise NightRefused("Nobody settled on a film for that night")
    if session.planned_start_utc is not None and session.planned_start_utc > now:
        raise NightRefused("That movie night hasn't happened yet")
    people = await progress(db, session)
    me = people[user.id]
    if not me.is_in:
        raise NightRefused("Only whoever was in can say")
    if me.watched is not None or spoke_for_everyone(session, people):
        await _already_said(db, me, user, watched)
        return

    day, _ = evening
    movie = await film_to_log(db, film) if watched else None
    seen = await viewings_that_evening(db, film, people, day)
    whom = [user.id]
    if everyone:
        # "We didn't" is not said of somebody whose diary says they did.
        whom = [
            who
            for who, part in people.items()
            if part.is_in and part.watched is None and (watched or who not in seen)
        ]
    for person in whom:
        viewing = None
        if movie is not None and person not in seen:
            viewing = WatchLog(
                id=uuid.uuid4(),
                movie_id=movie.id,
                user_id=person,
                watched_at=day,
                is_rewatch=await _seen_before(db, person, movie),
                # What the viewing was of, as the sync records it; null with no TMDB id.
                tmdb_id=movie.tmdb_id,
            )
            db.add(viewing)
            await db.flush()
        await _keep(
            db,
            session,
            person,
            watched=watched,
            watched_said_by=user.id,
            viewing_id=viewing.id if viewing is not None else None,
        )
    if watched:
        session.logged_suggestion_id = film.id
        session.logged_at_utc = session.logged_at_utc or now
    await db.flush()
    await publish(db, session.id, "logged", {})


async def take_it_back(
    db: AsyncSession, *, session: MovieNightSession, user: Profile, now: datetime | None = None
) -> None:
    """Undo the answer ``user`` gave, for everyone it was given for, or the one somebody else gave
    for them, for themselves alone; so it is asked again. Each viewing it wrote goes to the Trash,
    less any that is somebody's own by now. The caller commits."""
    now = now or utcnow()
    await hold(db, session)
    people = await progress(db, session)
    mine = {
        who: part
        for who, part in people.items()
        if part.watched is not None and user.id in (who, part.watched_said_by)
    }
    if not mine:
        return
    for person, part in mine.items():
        viewing = await db.get(WatchLog, part.viewing_id) if part.viewing_id is not None else None
        if viewing is not None and viewing.deleted_at is None:
            matched = viewing.letterboxd_viewing_id is not None
            kept = viewing.personal_rating is not None or viewing.review is not None
            if person != user.id and (matched or kept):
                continue
            if not matched:
                viewing.deleted_at = now
        await _keep(db, session, person, watched=None, watched_said_by=None, viewing_id=None)
    await db.flush()
    if not any(part.watched for part in (await progress(db, session)).values()):
        session.logged_suggestion_id = None
        session.logged_at_utc = None
        await db.flush()
    await publish(db, session.id, "logged", {})


async def _seen_before(db: AsyncSession, person: uuid.UUID, movie: Movie) -> bool:
    return bool(
        await db.scalar(
            select(
                exists().where(
                    WatchLog.movie_id == movie.id,
                    WatchLog.user_id == person,
                    WatchLog.deleted_at.is_(None),
                )
            )
        )
    )


async def _keep(
    db: AsyncSession,
    session: MovieNightSession,
    person: uuid.UUID,
    *,
    watched: bool | None,
    watched_said_by: uuid.UUID | None,
    viewing_id: uuid.UUID | None,
) -> None:
    await db.execute(
        update(MovieNightParticipant)
        .where(
            MovieNightParticipant.session_id == session.id,
            MovieNightParticipant.user_id == person,
        )
        .values(watched=watched, watched_said_by=watched_said_by, viewing_id=viewing_id)
        .execution_options(synchronize_session="fetch")
    )
