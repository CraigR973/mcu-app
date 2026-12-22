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

**A night nobody settled is asked about too** (AO1, #434), from six the morning after its
evening (`closing.py`). What a rule can settle is not put to anybody (#407): the night's only
match is its film, and somebody whose diary has exactly one of its films that evening has said.
Otherwise the question lists the films everyone picked, or with no match the three most picked,
and "None of these". The first answer that says a film settles the night on it, as of its
evening, in the name of whoever chose it (nobody's, for the only match); "None of these" speaks
for everyone who was in, as "We didn't" does. Taking back the last answer takes the film back
with it, so the question is asked again as it was.
"""

from __future__ import annotations

import uuid
from collections.abc import Container, Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import exists, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie import Movie
from src.models.movie_night import (
    MovieNightParticipant,
    MovieNightSession,
    MovieNightSuggestion,
    MovieNightVote,
)
from src.models.profile import Profile
from src.models.watch_log import WatchLog
from src.services.letterboxd.importer import APP_VIEWING_WINDOW_DAYS
from src.services.movie_night.agreement import agreed_films, most_picked
from src.services.movie_night.presence import Progress, progress
from src.services.movie_night.sessions import (
    NightRefused,
    called_off,
    hold,
    morning_after,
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


@dataclass(frozen=True)
class Afterwards:
    """A night somebody voted on and nobody settled, as the morning after asks about it (AO1)."""

    #: The evening it was for, in London; when that evening had gone; and the time the evening is
    #: kept as when a film is said for it: the time planned, or the last vote if that came later.
    day: date
    gone: datetime
    evening: datetime
    #: What to choose from: the films everyone who was in picked, or with none, the most picked.
    films: list[MovieNightSuggestion]
    #: Whether ``films`` is the night's only match, which is its film by rule (#407).
    by_rule: bool
    #: Each person whose diary has exactly one of ``films`` that evening, and which: their answer.
    diary: dict[uuid.UUID, uuid.UUID]


async def afterwards(
    db: AsyncSession, session: MovieNightSession, people: dict[uuid.UUID, Progress]
) -> Afterwards | None:
    """What the morning after a night nobody settled asks about. None for a night with a film, one
    called off, one nobody voted on, and one with no film anybody who was in picked."""
    if session.settled_suggestion_id is not None or called_off(session):
        return None
    last = await db.scalar(
        select(func.max(MovieNightVote.created_at_utc)).where(
            MovieNightVote.session_id == session.id
        )
    )
    if last is None:
        return None
    evening = max(last, session.planned_start_utc or last)
    gone = morning_after(evening)
    who = [person for person, part in people.items() if part.is_in]
    agreed = [found.film for found in await agreed_films(db, session_id=session.id, who=who)]
    films = agreed or await most_picked(db, session_id=session.id, who=who)
    if not films:
        return None
    day = london_day(gone) - timedelta(days=1)
    found: dict[uuid.UUID, set[uuid.UUID]] = {}
    for film in films:
        for person in await viewings_that_evening(db, film, people, day):
            found.setdefault(person, set()).add(film.id)
    return Afterwards(
        day=day,
        gone=gone,
        evening=evening,
        films=films,
        by_rule=len(agreed) == 1,
        diary={person: next(iter(ids)) for person, ids in found.items() if len(ids) == 1},
    )


def still_to_choose(
    after: Afterwards, people: dict[uuid.UUID, Progress], person: uuid.UUID, now: datetime
) -> bool:
    """Whether which film it was, if any, is this person's to say: the evening has gone, they were
    in, nobody has said for them, and their diary does not already say."""
    part = people.get(person, Progress())
    return after.gone <= now and part.is_in and part.watched is None and person not in after.diary


async def _none_of_these(
    db: AsyncSession,
    *,
    session: MovieNightSession,
    people: dict[uuid.UUID, Progress],
    after: Afterwards,
    user: Profile,
    everyone: bool,
) -> None:
    """ "None of these": as "We didn't", for everyone who was in and has not said, or for ``user``
    alone. It settles no film. Not said of somebody whose diary says they watched one."""
    whom = [user.id]
    if everyone:
        whom = [
            who
            for who, part in people.items()
            if part.is_in and part.watched is None and (who == user.id or who not in after.diary)
        ]
    for person in whom:
        await _keep(db, session, person, watched=False, watched_said_by=user.id, viewing_id=None)
    await db.flush()
    await publish(db, session.id, "logged", {})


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
    suggestion_id: uuid.UUID | None = None,
    now: datetime | None = None,
) -> None:
    """Whether the film settled on was watched, for everyone who was in and has not said, or for
    ``user`` alone. The caller commits.

    For a night nobody settled (AO1, #434), ``suggestion_id`` says which of the films it asks about
    was watched, and settles the night on it; with only one, it need not. Not watched is "None of
    these"."""
    now = now or utcnow()
    await hold(db, session)
    if called_off(session):
        raise NightRefused("That movie night was called off")
    skip: set[uuid.UUID] = set()
    if session.settled_suggestion_id is None:
        people = await progress(db, session)
        after = await afterwards(db, session, people)
        if after is None or after.gone > now:
            raise NightRefused("Nobody settled on a film for that night")
        me = people[user.id]
        if not me.is_in:
            raise NightRefused("Only whoever was in can say")
        if me.watched is not None:
            await _already_said(db, me, user, watched)
            return
        if not watched:
            await _none_of_these(
                db, session=session, people=people, after=after, user=user, everyone=everyone
            )
            return
        chosen = suggestion_id or (after.films[0].id if len(after.films) == 1 else None)
        if chosen is None:
            raise NightRefused("Say which film you watched")
        choice = next((film for film in after.films if film.id == chosen), None)
        if choice is None:
            raise NightRefused("That film is not one of the night's")
        session.settled_suggestion_id = choice.id
        session.settled_at_utc = after.evening
        session.settled_by = None if after.by_rule else user.id
        session.settled_late_at_utc = now
        session.matched_suggestion_id = choice.id
        await db.flush()
        await publish(db, session.id, "settled", {})
        # Somebody whose diary has another of the night's films watched that one.
        skip = {who for who, film in after.diary.items() if film != choice.id and who != user.id}
    elif suggestion_id is not None and suggestion_id != session.settled_suggestion_id:
        raise NightRefused("Somebody has already said which film it was")
    evening = the_evening(session)
    film = (
        await db.get(MovieNightSuggestion, session.settled_suggestion_id)
        if session.settled_suggestion_id is not None
        else None
    )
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
            if part.is_in
            and part.watched is None
            and who not in skip
            and (watched or who not in seen)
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
    left = await progress(db, session)
    if not any(part.watched for part in left.values()):
        session.logged_suggestion_id = None
        session.logged_at_utc = None
        await db.flush()
    if session.settled_late_at_utc is not None and all(
        part.watched is None for part in left.values()
    ):
        # A film said after the night was over (AO1) goes with the last answer that said it.
        session.settled_suggestion_id = None
        session.settled_at_utc = None
        session.settled_by = None
        session.settled_late_at_utc = None
        agreed = await agreed_films(
            db, session_id=session.id, who=[who for who, part in left.items() if part.is_in]
        )
        session.matched_suggestion_id = agreed[0].film.id if agreed else None
        await db.flush()
        await publish(db, session.id, "settled", {})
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
