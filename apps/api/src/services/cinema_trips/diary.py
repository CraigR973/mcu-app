"""After a cinema trip: "Did you watch it?" — AN2 (#430), by a night's rules (AL5, #427).

A trip that went ahead was never followed up, so nothing reached anyone's diary. **Now the app
asks, from six in the morning, London time, on the day after the showing** (by the cinema's own
date), in Home's Needs you of everyone going, for a week; and on the trip's own page for as long as
nobody has said. No push.

**The same answers as a night's.** "Yes, log it for us" and "We didn't" speak for everyone going who
has not said; "Just me" only for whoever says it, so each of the others is then asked about
themselves. The first answer stands and a contrary one is refused in words; two at once still make
one, as the trip's row is held while it is written. Undo removes exactly what that answer wrote.

**Dated the showing's day**, whenever it is answered, and a rewatch if they had seen it before.
Somebody whose diary already has the film within a day of the showing (Letterboxd may have brought
it in first) is not asked, and an answer for everyone writes them no second viewing; one Letterboxd
brings in afterwards is matched to the viewing logged here, as a night's is.

**Only for a film.** A trip whose film is a TMDB film, or a film in the archive, is asked; a listing
with no film (an event, a live screening) is not. A TMDB film the archive has no row for gets one,
with no copy, as a night's film nobody owns does (#269).
"""

from __future__ import annotations

import uuid
from collections.abc import Container, Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import status
from sqlalchemy import delete, exists, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.cinema_trip import CinemaTrip, CinemaTripInvitee, CinemaTripWatch
from src.models.movie import Movie
from src.models.profile import Profile
from src.models.watch_log import WatchLog
from src.schemas.movie_night import OwnViewingResponse, PersonResponse, WatchedResponse
from src.schemas.needs_you import TripDidYouWatch
from src.services.cinema_trips.trips import _local_date, _refuse, _trip_for
from src.services.letterboxd.importer import APP_VIEWING_WINDOW_DAYS

LONDON = ZoneInfo("Europe/London")

#: How long Home goes on asking. The trip's own page always does, as a night's does.
ASKED_FOR = timedelta(days=7)

#: How far back Home looks for a trip to ask about: a week of asking, after a showing on the
#: evening before, with a day to spare for a cinema abroad.
_LOOK_BACK = ASKED_FOR + timedelta(days=3)


class FilmInTrash(Exception):
    """The film is in the Trash: logging it would bring it back, which is the Trash's decision."""


@dataclass
class _Said:
    """One person going, and what has been said of them."""

    name: str
    watched: bool | None = None
    said_by: uuid.UUID | None = None
    viewing_id: uuid.UUID | None = None


def showing_day(trip: CinemaTrip) -> date:
    """The showing's date, by the cinema's own clock."""
    return _local_date(trip.starts_utc, trip.venue_timezone)


def asked_from(trip: CinemaTrip) -> datetime:
    """Six in the morning, London time, on the day after the showing (naive UTC)."""
    morning = datetime.combine(showing_day(trip) + timedelta(days=1), time(6), tzinfo=LONDON)
    return morning.astimezone(UTC).replace(tzinfo=None)


def _film_key(trip: CinemaTrip) -> tuple[str, str] | None:
    """``("tmdb", "123")`` or ``("movie", "<uuid>")``: a film. None for anything else."""
    kind, _, rest = trip.film_key.partition("-")
    return (kind, rest) if kind in ("tmdb", "movie") else None


def is_a_film(trip: CinemaTrip) -> bool:
    return _film_key(trip) is not None


async def film_row(db: AsyncSession, trip: CinemaTrip) -> Movie | None:
    """The archive's row for the trip's film, in the Trash or not; None while it has none."""
    key = _film_key(trip)
    if key is None:
        return None
    kind, value = key
    if kind == "movie":
        return await db.get(Movie, uuid.UUID(value))
    return (await db.scalars(select(Movie).where(Movie.tmdb_id == int(value)))).one_or_none()


async def film_to_log(db: AsyncSession, trip: CinemaTrip) -> Movie:
    """The row a viewing of the trip's film hangs on, made now for a TMDB film it lacks."""
    movie = await film_row(db, trip)
    key = _film_key(trip)
    if movie is not None and movie.deleted_at is None:
        return movie
    if movie is not None or key is None or key[0] != "tmdb":
        raise FilmInTrash("That film is in the Trash")
    movie = Movie(
        id=uuid.uuid4(),
        tmdb_id=int(key[1]),
        title=trip.film_title,
        original_title=trip.film_title,
        poster_path=trip.poster_path,
        media_type="film",
    )
    db.add(movie)
    await db.flush()
    return movie


async def going(db: AsyncSession, trip: CinemaTrip) -> dict[uuid.UUID, _Said]:
    """Everyone going, the proposer first, then by name, with what has been said of each."""
    proposer = await db.get(Profile, trip.proposer_id)
    assert proposer is not None
    rows = (
        await db.execute(
            select(Profile.id, Profile.display_name)
            .join(CinemaTripInvitee, CinemaTripInvitee.profile_id == Profile.id)
            .where(
                CinemaTripInvitee.trip_id == trip.id,
                CinemaTripInvitee.reply == "going",
                Profile.id != proposer.id,
            )
            .order_by(Profile.display_name, Profile.id)
        )
    ).tuples()
    people = {proposer.id: _Said(proposer.display_name)} | {who: _Said(name) for who, name in rows}
    answers = await db.scalars(
        select(CinemaTripWatch)
        .where(CinemaTripWatch.trip_id == trip.id)
        .execution_options(populate_existing=True)
    )
    for answer in answers:
        said = people.get(answer.profile_id)
        if said is not None:
            said.watched = answer.watched
            said.said_by = answer.said_by
            said.viewing_id = answer.viewing_id
    return people


async def viewings_that_day(
    db: AsyncSession, trip: CinemaTrip, people: Iterable[uuid.UUID], day: date
) -> dict[uuid.UUID, WatchLog]:
    """The viewing of the film each person's diary has within a day of the showing, however it
    got there, the closest date first, as a night's are found."""
    movie = await film_row(db, trip)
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


def still_to_say(
    trip: CinemaTrip,
    people: dict[uuid.UUID, _Said],
    person: uuid.UUID,
    seen: Container[uuid.UUID],
    now: datetime,
) -> bool:
    """Whether the question is this person's to answer: a trip for a film, not cancelled, whose
    morning after has come; they are going, nobody has said of them, and their diary does not
    already have it (``seen``)."""
    said = people.get(person)
    return (
        trip.cancelled_at_utc is None
        and is_a_film(trip)
        and asked_from(trip) <= now
        and said is not None
        and said.watched is None
        and person not in seen
    )


def for_themselves(
    people: dict[uuid.UUID, _Said], person: uuid.UUID, seen: Container[uuid.UUID]
) -> bool:
    """Whether this person answers only for themselves: nobody else is going, or somebody else
    has already said, or has it in their diary."""
    others = [who for who in people if who != person]
    return not others or any(people[who].watched is not None or who in seen for who in others)


def _already_said(said: _Said, user: Profile, watched: bool, names: dict[uuid.UUID, str]) -> None:
    """Refuse an answer that goes against the one there is. The same one again changes nothing."""
    if said.watched == watched:
        return
    if said.said_by == user.id:
        raise _refuse(status.HTTP_409_CONFLICT, "You have already said. Undo that first")
    who = names.get(said.said_by, "Somebody") if said.said_by is not None else "Somebody"
    raise _refuse(
        status.HTTP_409_CONFLICT,
        f"{who} has already logged it for you"
        if said.watched
        else f"{who} has already said you didn't watch it",
    )


async def say_watched(
    db: AsyncSession,
    *,
    trip_id: uuid.UUID,
    user: Profile,
    watched: bool,
    everyone: bool,
    now: datetime,
) -> CinemaTrip:
    """Whether the film was watched, for everyone going who has not said, or for ``user`` alone.
    The caller commits."""
    trip = await _trip_for(db, trip_id, user, lock=True)
    if trip.cancelled_at_utc is not None:
        raise _refuse(status.HTTP_409_CONFLICT, "That trip was cancelled")
    if not is_a_film(trip):
        raise _refuse(status.HTTP_409_CONFLICT, "That showing has no film to log")
    if asked_from(trip) > now:
        raise _refuse(status.HTTP_409_CONFLICT, "You can say from the morning after the showing")
    people = await going(db, trip)
    me = people.get(user.id)
    if me is None:
        raise _refuse(status.HTTP_409_CONFLICT, "Only somebody who was going can say")
    if me.watched is not None:
        _already_said(me, user, watched, {who: said.name for who, said in people.items()})
        return trip

    day = showing_day(trip)
    try:
        movie = await film_to_log(db, trip) if watched else None
    except FilmInTrash as exc:
        raise _refuse(status.HTTP_409_CONFLICT, str(exc)) from exc
    seen = await viewings_that_day(db, trip, people, day)
    whom = [user.id]
    if everyone:
        # "We didn't" is not said of somebody whose diary says they did.
        whom = [
            who
            for who, said in people.items()
            if said.watched is None and (watched or who not in seen)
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
                tmdb_id=movie.tmdb_id,
            )
            db.add(viewing)
            await db.flush()
        db.add(
            CinemaTripWatch(
                id=uuid.uuid4(),
                trip_id=trip.id,
                profile_id=person,
                watched=watched,
                said_by=user.id,
                viewing_id=viewing.id if viewing is not None else None,
            )
        )
    await db.flush()
    return trip


async def take_it_back(
    db: AsyncSession, *, trip_id: uuid.UUID, user: Profile, now: datetime
) -> CinemaTrip:
    """Undo the answer ``user`` gave, for everyone it was given for, or the one somebody else gave
    for them, for themselves alone; so it is asked again. Each viewing it wrote goes to the Trash,
    less any that is somebody else's own by now (rated, reviewed, or matched on Letterboxd).
    Nothing to take back is a retry, answered with the trip. The caller commits."""
    trip = await _trip_for(db, trip_id, user, lock=True)
    mine = list(
        await db.scalars(
            select(CinemaTripWatch).where(
                CinemaTripWatch.trip_id == trip.id,
                or_(CinemaTripWatch.profile_id == user.id, CinemaTripWatch.said_by == user.id),
            )
        )
    )
    gone = []
    for answer in mine:
        viewing = (
            await db.get(WatchLog, answer.viewing_id) if answer.viewing_id is not None else None
        )
        if viewing is not None and viewing.deleted_at is None:
            matched = viewing.letterboxd_viewing_id is not None
            kept = viewing.personal_rating is not None or viewing.review is not None
            if answer.profile_id != user.id and (matched or kept):
                continue
            if not matched:
                viewing.deleted_at = now
        gone.append(answer.id)
    if gone:
        await db.execute(delete(CinemaTripWatch).where(CinemaTripWatch.id.in_(gone)))
    await db.flush()
    return trip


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


async def watched_block(
    db: AsyncSession, trip: CinemaTrip, reader: Profile, now: datetime
) -> WatchedResponse | None:
    """What the trip's page says of it: from the morning after a trip for a film that went
    ahead, who watched it, and whether it is still the reader's to say."""
    if trip.cancelled_at_utc is not None or not is_a_film(trip) or asked_from(trip) > now:
        return None
    people = await going(db, trip)
    day = showing_day(trip)
    seen = await viewings_that_day(db, trip, people, day)
    watched = [who for who, said in people.items() if said.watched or who in seen]
    mine = people.get(reader.id)
    own = seen.get(reader.id)
    return WatchedResponse(
        day=day,
        asked=still_to_say(trip, people, reader.id, seen, now),
        justYou=for_themselves(people, reader.id, seen),
        you=True if reader.id in watched else (mine.watched if mine is not None else None),
        canUndo=mine is not None and mine.watched is not None,
        by=[PersonResponse(id=who, displayName=people[who].name) for who in watched],
        viewing=(
            OwnViewingResponse(
                id=own.id,
                rating=float(own.personal_rating) if own.personal_rating is not None else None,
            )
            if own is not None
            else None
        ),
    )


async def did_you_watch(db: AsyncSession, person: Profile, now: datetime) -> list[TripDidYouWatch]:
    """Trips whose showing has gone, for ``person`` to say whether they watched the film: from
    the morning after, for a week; the latest showing first."""
    trips = (
        await db.scalars(
            select(CinemaTrip)
            .where(
                CinemaTrip.cancelled_at_utc.is_(None),
                CinemaTrip.starts_utc.between(now - _LOOK_BACK, now),
                or_(
                    CinemaTrip.proposer_id == person.id,
                    exists().where(
                        CinemaTripInvitee.trip_id == CinemaTrip.id,
                        CinemaTripInvitee.profile_id == person.id,
                        CinemaTripInvitee.reply == "going",
                    ),
                ),
                ~exists().where(
                    CinemaTripWatch.trip_id == CinemaTrip.id,
                    CinemaTripWatch.profile_id == person.id,
                ),
            )
            .order_by(CinemaTrip.starts_utc.desc(), CinemaTrip.id)
        )
    ).all()
    asks = []
    for trip in trips:
        if not is_a_film(trip) or not asked_from(trip) <= now < asked_from(trip) + ASKED_FOR:
            continue
        people = await going(db, trip)
        day = showing_day(trip)
        seen = await viewings_that_day(db, trip, people, day)
        if not still_to_say(trip, people, person.id, seen, now):
            continue
        others = [who for who in people if who != person.id]
        movie = await film_row(db, trip)
        asks.append(
            TripDidYouWatch(
                tripId=trip.id,
                movieId=movie.id if movie is not None and movie.deleted_at is None else None,
                title=trip.film_title,
                posterPath=trip.poster_path,
                day=day,
                plannedStart=trip.starts_utc,
                venueName=trip.venue_name,
                withNames=[people[who].name for who in others],
                watchedNames=[
                    people[who].name for who in others if people[who].watched or who in seen
                ],
                justYou=for_themselves(people, person.id, seen),
            )
        )
    return asks
