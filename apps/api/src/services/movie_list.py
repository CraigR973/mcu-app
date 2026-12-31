"""A night's list of films, or a watchlist: people add any film to it and upvote what they want
to see (AT2, #474; per night since AU2, #475).

**A film is on a list while somebody's upvote on it stands.** One that came with a copied night
is also on it while nobody has upvoted it (#476). An upvote is removed by taking it
back. It is *spent*, without being removed, once the film next appears in that person's diary:
an entry written after the upvote, for that day or later, however it got there (logged here or
synced from Letterboxd). Worked out on every read, so undoing the entry brings the upvote back.
A night that has ended is read as it stood, spent upvotes and all.

A night from before nights had lists (#475) has no rows here: its list is the films people put
forward on it, each with the upvote of whoever did, as migration 095 read them (`put_forward`,
AV2, #479).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import ColumnElement, Date, and_, case, cast, delete, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute, aliased

from src.clock import utcnow
from src.models.movie import Movie
from src.models.movie_list import MovieListFilm, MovieListVote
from src.models.movie_night import MovieNightSession, MovieNightSuggestion
from src.models.profile import Profile
from src.models.watch_log import WatchLog
from src.services.movie_night.sessions import called_off

#: Taken by every write, for the length of its transaction: two people adding one film at once
#: make one card with two upvotes, not an error for one of them.
_LOCK = func.pg_advisory_xact_lock(func.hashtext("movie-list"))


#: The shelf, read a second time beside `Movie`.
_Shelf = aliased(Movie)


class ListRefused(Exception):
    """The film cannot be added or is not there. The message is for the person."""


@dataclass(frozen=True)
class OnList:
    """Which list: one night's, or one watchlist. Exactly one of the two."""

    night_id: uuid.UUID | None = None
    watchlist_id: uuid.UUID | None = None

    def holds(self) -> ColumnElement[bool]:
        if self.night_id is not None:
            return MovieListFilm.night_id == self.night_id
        return MovieListFilm.watchlist_id == self.watchlist_id


def _in_their_diary_since(
    voter: InstrumentedAttribute[Any],
    voted_at: InstrumentedAttribute[datetime],
    movie_id: InstrumentedAttribute[Any],
    tmdb_id: InstrumentedAttribute[int | None],
) -> ColumnElement[bool]:
    """The film has appeared in this person's diary since they asked for it."""
    voted_day = cast(func.timezone("Europe/London", func.timezone("UTC", voted_at)), Date)
    same_film = or_(
        WatchLog.movie_id == movie_id,
        and_(
            tmdb_id.is_not(None),
            Movie.tmdb_id == tmdb_id,
            Movie.media_type.is_distinct_from("tv"),
        ),
    )
    return exists(
        select(WatchLog.id)
        .join(Movie, Movie.id == WatchLog.movie_id)
        .where(
            WatchLog.user_id == voter,
            WatchLog.deleted_at.is_(None),
            WatchLog.created_at > voted_at,
            WatchLog.watched_at >= voted_day,
            same_film,
            # A viewing whose own TMDB id names another film is not of this one.
            or_(
                WatchLog.tmdb_id.is_(None),
                Movie.tmdb_id.is_(None),
                WatchLog.tmdb_id == Movie.tmdb_id,
            ),
        )
        .correlate(voter.class_, movie_id.class_)
    )


def _spent() -> ColumnElement[bool]:
    """This upvote's film has since appeared in its voter's diary."""
    return _in_their_diary_since(
        MovieListVote.user_id,
        MovieListVote.voted_at_utc,
        MovieListFilm.movie_id,
        MovieListFilm.tmdb_id,
    )


async def standing_votes(
    db: AsyncSession,
    on: OnList,
    *,
    film_ids: list[uuid.UUID] | None = None,
    spent_too: bool = False,
) -> list[tuple[MovieListFilm, uuid.UUID, str, datetime]]:
    """Every upvote on a list that stands, with its film and who gave it."""
    query = (
        select(MovieListFilm, Profile.id, Profile.display_name, MovieListVote.voted_at_utc)
        .join(MovieListVote, MovieListVote.film_id == MovieListFilm.id)
        .join(Profile, Profile.id == MovieListVote.user_id)
        .where(Profile.deleted_at.is_(None), on.holds())
    )
    if not spent_too:
        query = query.where(~_spent())
    if film_ids is not None:
        query = query.where(MovieListFilm.id.in_(film_ids))
    return list((await db.execute(query)).tuples())


async def unvoted(db: AsyncSession, on: OnList) -> list[MovieListFilm]:
    """Films on a list with no upvote at all: those that came with a copied night."""
    voted = exists(select(MovieListVote.id).where(MovieListVote.film_id == MovieListFilm.id))
    return list(
        await db.scalars(
            select(MovieListFilm).where(on.holds(), MovieListFilm.carried_over, ~voted)
        )
    )


async def films_on(db: AsyncSession, on: OnList) -> dict[uuid.UUID, MovieListFilm]:
    """Every film on a list as it is now."""
    films = {film.id: film for film, _, _, _ in await standing_votes(db, on)}
    films.update({film.id: film for film in await unvoted(db, on)})
    return films


async def add_film(
    db: AsyncSession,
    *,
    user: Profile,
    on: OnList,
    movie_id: uuid.UUID | None = None,
    tmdb_id: int | None = None,
    title: str | None = None,
    year: int | None = None,
    poster_path: str | None = None,
    now: datetime | None = None,
) -> tuple[MovieListFilm, bool]:
    """Add any film, with this person's upvote. Returns its card, and whether it was already on
    the list, in which case adding it was upvoting it. The caller commits."""
    if (movie_id is None) == (tmdb_id is None):
        raise ListRefused("Name exactly one of a collection film or a TMDB film")
    await db.execute(select(_LOCK))
    movie: Movie | None
    if movie_id is not None:
        movie = await db.get(Movie, movie_id)
        if movie is None or movie.deleted_at is not None:
            raise ListRefused("That film is not in the collection")
        tmdb_id = None if movie.media_type == "tv" else movie.tmdb_id
    else:
        if not title:
            raise ListRefused("A film outside the collection needs a title")
        movie = await db.scalar(
            select(Movie)
            .where(Movie.tmdb_id == tmdb_id, Movie.media_type.is_distinct_from("tv"))
            .order_by(Movie.deleted_at.asc().nulls_first(), Movie.id)
            .limit(1)
        )
    named: list[ColumnElement[bool]] = []
    if movie is not None:
        named.append(MovieListFilm.movie_id == movie.id)
    if tmdb_id is not None:
        named.append(MovieListFilm.tmdb_id == tmdb_id)
    film = await db.scalar(
        select(MovieListFilm)
        .where(on.holds(), or_(*named))
        .order_by(MovieListFilm.created_at_utc)
        .limit(1)
    )
    now = now or utcnow()
    if film is None:
        film = MovieListFilm(
            id=uuid.uuid4(),
            night_id=on.night_id,
            watchlist_id=on.watchlist_id,
            movie_id=movie.id if movie else None,
            tmdb_id=tmdb_id,
            title=(movie.title if movie else title) or "Untitled",
            year=movie.year if movie else year,
            poster_path=movie.poster_path if movie else poster_path,
            added_by=user.id,
            created_at_utc=now,
        )
        db.add(film)
        await db.flush()
        already = False
    else:
        already = bool(await standing_votes(db, _of(film), film_ids=[film.id]))
    await _upvote(db, film=film, user=user, now=now)
    return film, already


def _of(film: MovieListFilm) -> OnList:
    return OnList(night_id=film.night_id, watchlist_id=film.watchlist_id)


async def _upvote(db: AsyncSession, *, film: MovieListFilm, user: Profile, now: datetime) -> None:
    if any(
        voter == user.id
        for _, voter, _, _ in await standing_votes(db, _of(film), film_ids=[film.id])
    ):
        return
    vote = await db.scalar(
        select(MovieListVote).where(
            MovieListVote.film_id == film.id, MovieListVote.user_id == user.id
        )
    )
    if vote is None:
        db.add(MovieListVote(id=uuid.uuid4(), film_id=film.id, user_id=user.id, voted_at_utc=now))
    else:
        # Spent by a viewing, and wanted again.
        vote.voted_at_utc = now
    await db.flush()


async def set_upvote(
    db: AsyncSession, *, film_id: uuid.UUID, user: Profile, on: bool, now: datetime | None = None
) -> None:
    """Upvote, or take it back. The caller commits."""
    await db.execute(select(_LOCK))
    film = await db.get(MovieListFilm, film_id)
    if film is None:
        raise ListRefused("That film is not on the list")
    if on:
        await _upvote(db, film=film, user=user, now=now or utcnow())
    else:
        await db.execute(
            delete(MovieListVote).where(
                MovieListVote.film_id == film.id, MovieListVote.user_id == user.id
            )
        )


async def remove_film(db: AsyncSession, *, film: MovieListFilm) -> None:
    """Take a film off a watchlist, whoever wants it, or off a night, where only one that came
    with a copy and that nobody has upvoted can be (AV2, #479): any other goes with its last
    upvote. The caller commits."""
    await db.execute(select(_LOCK))
    if film.night_id is not None:
        if not film.carried_over:
            raise ListRefused("Take your upvote back instead")
        # Read once the list is held: somebody may have upvoted it since the screen was drawn.
        if await db.scalar(
            select(MovieListVote.id).where(MovieListVote.film_id == film.id).limit(1)
        ):
            raise ListRefused("Somebody has just upvoted that film")
    await db.execute(delete(MovieListFilm).where(MovieListFilm.id == film.id))


@dataclass(frozen=True)
class PutForward:
    """A film on a night from before nights had lists, and who put it forward."""

    id: uuid.UUID
    movie_id: uuid.UUID | None
    tmdb_id: int | None
    title: str
    year: int | None
    poster_path: str | None
    added_by: uuid.UUID
    created_at_utc: datetime
    people: list[tuple[uuid.UUID, str]]


async def put_forward(
    db: AsyncSession, night_id: uuid.UUID, *, spent_too: bool = True
) -> list[PutForward]:
    """The films people put forward on a night with no list of its own, each once; none for a
    night that has one. Those the night dealt itself are nobody's. Without ``spent_too``, a film
    counts only while somebody who put it forward has not logged it since."""
    if await db.scalar(select(MovieListFilm.id).where(MovieListFilm.night_id == night_id).limit(1)):
        return []
    query = (
        select(MovieNightSuggestion, Movie, Profile.id, Profile.display_name)
        .join(Profile, Profile.id == MovieNightSuggestion.suggested_by)
        .outerjoin(
            Movie,
            Movie.id
            == case(
                (MovieNightSuggestion.movie_id.is_not(None), MovieNightSuggestion.movie_id),
                # One nobody owned then may be on the shelf now.
                else_=select(_Shelf.id)
                .where(
                    _Shelf.tmdb_id == MovieNightSuggestion.tmdb_id,
                    _Shelf.media_type.is_distinct_from("tv"),
                )
                .order_by(_Shelf.deleted_at.asc().nulls_first(), _Shelf.id)
                .limit(1)
                .correlate(MovieNightSuggestion)
                .scalar_subquery(),
            ),
        )
        .where(MovieNightSuggestion.session_id == night_id, Profile.deleted_at.is_(None))
        .order_by(MovieNightSuggestion.created_at_utc, MovieNightSuggestion.id)
    )
    if not spent_too:
        query = query.where(
            ~_in_their_diary_since(
                MovieNightSuggestion.suggested_by,
                MovieNightSuggestion.created_at_utc,
                MovieNightSuggestion.movie_id,
                MovieNightSuggestion.tmdb_id,
            )
        )
    films: dict[uuid.UUID | int, PutForward] = {}
    for card, movie, person_id, name in (await db.execute(query)).tuples():
        key = movie.id if movie is not None else card.tmdb_id
        if key is None:
            continue
        if key in films:
            if person_id not in {voter for voter, _ in films[key].people}:
                films[key].people.append((person_id, name))
            continue
        on_tv = movie is not None and movie.media_type == "tv"
        films[key] = PutForward(
            id=card.id,
            movie_id=movie.id if movie is not None else None,
            tmdb_id=None if on_tv else (movie.tmdb_id if movie is not None else card.tmdb_id),
            title=movie.title if movie is not None else card.title,
            year=movie.year if movie is not None else card.year,
            poster_path=(movie.poster_path if movie is not None else None) or card.poster_path,
            added_by=person_id,
            created_at_utc=card.created_at_utc,
            people=[(person_id, name)],
        )
    return list(films.values())


async def films_to_bring(
    db: AsyncSession, night: MovieNightSession
) -> list[MovieListFilm | PutForward]:
    """What a copy of a night can bring: its films as they are now, less the one it came to,
    which it has had (AV2, #479). A night that was called off never had it, so that comes too."""
    films: list[MovieListFilm | PutForward] = [
        *(await films_on(db, OnList(night_id=night.id))).values(),
        *await put_forward(db, night.id, spent_too=False),
    ]
    came_to = night.settled_suggestion_id or night.matched_suggestion_id
    chosen = await db.get(MovieNightSuggestion, came_to) if came_to is not None else None
    if chosen is None or called_off(night):
        return films
    movie = await db.get(Movie, chosen.movie_id) if chosen.movie_id is not None else None
    tmdb_id = movie.tmdb_id if movie is not None and movie.media_type != "tv" else chosen.tmdb_id
    return [
        film
        for film in films
        if not (chosen.movie_id is not None and film.movie_id == chosen.movie_id)
        and not (tmdb_id is not None and film.tmdb_id == tmdb_id)
    ]


async def copy_list(
    db: AsyncSession,
    *,
    from_night: MovieNightSession,
    to_night: uuid.UUID,
    only: set[uuid.UUID] | None = None,
) -> None:
    """A new night starts with another's films, or those of them in ``only``, and nobody's upvotes
    (#476, #477). One that has left the list, being watched since, does not come, nor does the
    one that night came to (#479). The caller commits."""
    for film in await films_to_bring(db, from_night):
        if only is not None and film.id not in only:
            continue
        db.add(
            MovieListFilm(
                id=uuid.uuid4(),
                night_id=to_night,
                movie_id=film.movie_id,
                tmdb_id=film.tmdb_id,
                title=film.title,
                year=film.year,
                poster_path=film.poster_path,
                added_by=film.added_by,
                created_at_utc=film.created_at_utc,
                carried_over=True,
            )
        )
    await db.flush()
