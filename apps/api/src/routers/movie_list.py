"""The one movie list everybody shares (AT2, #474). The rules are `services/movie_list`."""

from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from src.auth import CurrentUser, SignedInUser
from src.clock import utcnow
from src.models.movie import Movie
from src.models.movie_list import MovieListFilm
from src.models.movie_night import MovieNightParticipant
from src.models.profile import Profile
from src.routers.movies import Database
from src.schemas.movie_list import (
    IdeaListResponse,
    IdeaResponse,
    ListFilmResponse,
    MovieListResponse,
    UpvoteRequest,
)
from src.schemas.movie_night import CopyPlaceResponse, PersonResponse, SuggestionRequest
from src.services.movie_list import ListRefused, add_film, set_upvote, standing_votes
from src.services.movie_night.deal import dealt_films
from src.services.movie_night.details import copy_places

router = APIRouter(prefix="/api/v1", tags=["movie-list"])


async def _list(db: Database, reader: Profile, night_id: uuid.UUID | None) -> MovieListResponse:
    going: set[uuid.UUID] | None = None
    if night_id is not None:
        going = set(
            await db.scalars(
                select(MovieNightParticipant.user_id).where(
                    MovieNightParticipant.session_id == night_id,
                    MovieNightParticipant.cant_make_it_at_utc.is_(None),
                )
            )
        )
        # Only somebody on the night may ask how its people voted.
        if reader.id not in set(
            await db.scalars(
                select(MovieNightParticipant.user_id).where(
                    MovieNightParticipant.session_id == night_id
                )
            )
        ):
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Movie night not found")
    films: dict[uuid.UUID, MovieListFilm] = {}
    voters: dict[uuid.UUID, list[tuple[uuid.UUID, str]]] = {}
    latest: dict[uuid.UUID, float] = {}
    for film, voter, name, voted_at in await standing_votes(db):
        films[film.id] = film
        voters.setdefault(film.id, []).append((voter, name))
        latest[film.id] = max(latest.get(film.id, 0), voted_at.timestamp())
    movie_ids = [film.movie_id for film in films.values() if film.movie_id]
    movies = {
        movie.id: movie for movie in await db.scalars(select(Movie).where(Movie.id.in_(movie_ids)))
    }
    places = await copy_places(db, movie_ids)

    def coming(film_id: uuid.UUID) -> int:
        return sum(1 for voter, _ in voters[film_id] if going is not None and voter in going)

    order = sorted(
        films.values(),
        key=lambda film: (-coming(film.id), -len(voters[film.id]), -latest[film.id], film.title),
    )
    items = []
    for film in order:
        movie = movies.get(film.movie_id) if film.movie_id else None
        copies = places.get(film.movie_id, []) if film.movie_id else []
        items.append(
            ListFilmResponse(
                id=film.id,
                movieId=film.movie_id,
                tmdbId=film.tmdb_id,
                title=movie.title if movie else film.title,
                year=movie.year if movie else film.year,
                posterPath=(movie.poster_path if movie else None) or film.poster_path,
                runtimeMinutes=movie.runtime_minutes if movie else None,
                places=[
                    CopyPlaceResponse(location=c.location, section=c.section, shelf=c.shelf)
                    for c in copies
                ],
                owned=bool(copies),
                upvotes=[
                    PersonResponse(id=voter, displayName=name)
                    for voter, name in sorted(
                        voters[film.id], key=lambda v: (v[0] != reader.id, v[1])
                    )
                ],
                mine=any(voter == reader.id for voter, _ in voters[film.id]),
                goingUpvotes=coming(film.id) if going is not None else None,
            )
        )
    return MovieListResponse(items=items, total=len(items))


def _refused(exc: ListRefused) -> HTTPException:
    code = status.HTTP_404_NOT_FOUND if "on the list" in str(exc) else 422
    return HTTPException(code, detail=str(exc))


@router.get("/movie-list", response_model=MovieListResponse)
async def read_list(
    user: CurrentUser, db: Database, nightId: uuid.UUID | None = None
) -> MovieListResponse:
    return await _list(db, user, nightId)


@router.post("/movie-list", response_model=MovieListResponse, status_code=status.HTTP_201_CREATED)
async def add_to_list(
    payload: SuggestionRequest, user: SignedInUser, db: Database
) -> MovieListResponse:
    """Anybody, any film, owned or not. One already there is upvoted instead."""
    try:
        film, already = await add_film(
            db,
            user=user,
            movie_id=payload.movieId,
            tmdb_id=payload.tmdbId,
            title=payload.title,
            year=payload.year,
            poster_path=payload.posterPath,
        )
    except ListRefused as exc:
        raise _refused(exc) from exc
    await db.commit()
    answer = await _list(db, user, None)
    answer.addedId, answer.alreadyThere = film.id, already
    return answer


@router.put("/movie-list/{film_id}/upvote", response_model=MovieListResponse)
async def upvote(
    film_id: uuid.UUID, payload: UpvoteRequest, user: SignedInUser, db: Database
) -> MovieListResponse:
    try:
        await set_upvote(db, film_id=film_id, user=user, on=payload.on)
    except ListRefused as exc:
        raise _refused(exc) from exc
    await db.commit()
    return await _list(db, user, None)


@router.get("/movie-list/ideas", response_model=IdeaListResponse)
async def read_ideas(user: CurrentUser, db: Database) -> IdeaListResponse:
    """Ten from the shelf for whoever is stuck, the same all day and different tomorrow."""
    listed = {film.movie_id for film, _, _, _ in await standing_votes(db)}
    people = list(
        await db.scalars(select(Profile.id).where(Profile.is_active, Profile.deleted_at.is_(None)))
    )
    today: date = utcnow().date()
    dealt = await dealt_films(db, seed=today.isoformat(), people=people, without=listed)
    items = [
        IdeaResponse(
            movieId=movie.id,
            tmdbId=movie.tmdb_id,
            title=movie.title,
            year=movie.year,
            posterPath=movie.poster_path,
            reason=reason,
        )
        for movie, reason in dealt
    ]
    return IdeaListResponse(items=items, total=len(items))
