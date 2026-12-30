"""The one movie list (AT2, #474): everybody adds any film to it and upvotes what they want to see.

**A film is on the list while somebody's upvote on it stands.** An upvote is removed by taking it
back. It is *spent*, without being removed, once the film next appears in that person's diary:
an entry written after the upvote, for that day or later, however it got there (logged here or
synced from Letterboxd). Worked out on every read, so undoing the entry brings the upvote back.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import ColumnElement, Date, and_, cast, delete, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie import Movie
from src.models.movie_list import MovieListFilm, MovieListVote
from src.models.profile import Profile
from src.models.watch_log import WatchLog

#: Taken by every write, for the length of its transaction: two people adding one film at once
#: make one card with two upvotes, not an error for one of them.
_LOCK = func.pg_advisory_xact_lock(func.hashtext("movie-list"))


class ListRefused(Exception):
    """The film cannot be added or is not there. The message is for the person."""


def _spent() -> ColumnElement[bool]:
    """This upvote's film has since appeared in its voter's diary."""
    voted_day = cast(
        func.timezone("Europe/London", func.timezone("UTC", MovieListVote.voted_at_utc)), Date
    )
    same_film = or_(
        WatchLog.movie_id == MovieListFilm.movie_id,
        and_(
            MovieListFilm.tmdb_id.is_not(None),
            Movie.tmdb_id == MovieListFilm.tmdb_id,
            Movie.media_type.is_distinct_from("tv"),
        ),
    )
    return exists(
        select(WatchLog.id)
        .join(Movie, Movie.id == WatchLog.movie_id)
        .where(
            WatchLog.user_id == MovieListVote.user_id,
            WatchLog.deleted_at.is_(None),
            WatchLog.created_at > MovieListVote.voted_at_utc,
            WatchLog.watched_at >= voted_day,
            same_film,
            # A viewing whose own TMDB id names another film is not of this one.
            or_(
                WatchLog.tmdb_id.is_(None),
                Movie.tmdb_id.is_(None),
                WatchLog.tmdb_id == Movie.tmdb_id,
            ),
        )
        .correlate(MovieListFilm, MovieListVote)
    )


async def standing_votes(
    db: AsyncSession, film_ids: list[uuid.UUID] | None = None
) -> list[tuple[MovieListFilm, uuid.UUID, str, datetime]]:
    """Every upvote that stands, with its film and who gave it."""
    query = (
        select(MovieListFilm, Profile.id, Profile.display_name, MovieListVote.voted_at_utc)
        .join(MovieListVote, MovieListVote.film_id == MovieListFilm.id)
        .join(Profile, Profile.id == MovieListVote.user_id)
        .where(Profile.deleted_at.is_(None), ~_spent())
    )
    if film_ids is not None:
        query = query.where(MovieListFilm.id.in_(film_ids))
    return list((await db.execute(query)).tuples())


async def add_film(
    db: AsyncSession,
    *,
    user: Profile,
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
        select(MovieListFilm).where(or_(*named)).order_by(MovieListFilm.created_at_utc).limit(1)
    )
    now = now or utcnow()
    if film is None:
        film = MovieListFilm(
            id=uuid.uuid4(),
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
        already = bool(await standing_votes(db, [film.id]))
    await _upvote(db, film=film, user=user, now=now)
    return film, already


async def _upvote(db: AsyncSession, *, film: MovieListFilm, user: Profile, now: datetime) -> None:
    if any(voter == user.id for _, voter, _, _ in await standing_votes(db, [film.id])):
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
