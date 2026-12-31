"""A night's list of films, and a watchlist's. The rules are `services/movie_list`."""

from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from src.auth import CurrentUser, SignedInUser
from src.clock import utcnow
from src.models.movie import Movie
from src.models.movie_list import MovieListFilm
from src.models.movie_night import MovieNightParticipant, MovieNightSession
from src.models.profile import Profile
from src.routers.movies import Database
from src.schemas.movie_list import (
    IdeaListResponse,
    IdeaResponse,
    ListAddRequest,
    ListFilmResponse,
    MovieListResponse,
    UpvoteRequest,
)
from src.schemas.movie_night import CopyPlaceResponse, PersonResponse
from src.services.movie_list import (
    ListRefused,
    OnList,
    PutForward,
    add_film,
    films_on,
    put_forward,
    remove_film,
    set_upvote,
    standing_votes,
    unvoted,
)
from src.services.movie_night.closing import close_due
from src.services.movie_night.deal import dealt_films
from src.services.movie_night.details import copy_places
from src.services.movie_night.sessions import publish
from src.services.watchlists import watchlist_of

router = APIRouter(prefix="/api/v1", tags=["movie-list"])


def _named(night_id: uuid.UUID | None, watchlist_id: uuid.UUID | None) -> OnList:
    if (night_id is None) == (watchlist_id is None):
        raise HTTPException(422, detail="Name a movie night or a watchlist")
    return OnList(night_id=night_id, watchlist_id=watchlist_id)


async def _open_to(db: Database, reader: Profile, on: OnList, *, write: bool = False) -> bool:
    """Refuse anybody not on the list, and any change to a night that has ended. Returns whether
    it is a night that has ended."""
    if on.watchlist_id is not None:
        if await watchlist_of(db, on.watchlist_id, reader.id) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Watchlist not found")
        return False
    if write:
        await close_due(db)
    night = await db.scalar(
        select(MovieNightSession)
        .join(MovieNightParticipant, MovieNightParticipant.session_id == MovieNightSession.id)
        .where(MovieNightSession.id == on.night_id, MovieNightParticipant.user_id == reader.id)
    )
    if night is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Movie night not found")
    ended = night.status != "open"
    if write and ended:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="That movie night has ended")
    return ended


async def _list(db: Database, reader: Profile, on: OnList) -> MovieListResponse:
    ended = await _open_to(db, reader, on)
    going: set[uuid.UUID] | None = None
    if on.night_id is not None:
        going = set(
            await db.scalars(
                select(MovieNightParticipant.user_id).where(
                    MovieNightParticipant.session_id == on.night_id,
                    MovieNightParticipant.cant_make_it_at_utc.is_(None),
                )
            )
        )
    films: dict[uuid.UUID, MovieListFilm | PutForward] = {}
    voters: dict[uuid.UUID, list[tuple[uuid.UUID, str]]] = {}
    latest: dict[uuid.UUID, float] = {}
    for voted, voter, name, voted_at in await standing_votes(db, on, spent_too=ended):
        films[voted.id] = voted
        voters.setdefault(voted.id, []).append((voter, name))
        latest[voted.id] = max(latest.get(voted.id, 0), voted_at.timestamp())
    for carried in await unvoted(db, on):
        films[carried.id] = carried
        voters[carried.id] = []
        latest[carried.id] = carried.created_at_utc.timestamp()
    if ended and on.night_id is not None:
        # A night from before nights had lists: what people put forward on it (AV2, #479).
        for old in await put_forward(db, on.night_id):
            films[old.id] = old
            voters[old.id] = old.people
            latest[old.id] = old.created_at_utc.timestamp()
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


async def _film(db: Database, reader: Profile, film_id: uuid.UUID) -> tuple[MovieListFilm, OnList]:
    """A card on a list this person may change."""
    film = await db.get(MovieListFilm, film_id)
    if film is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="That film is not on the list")
    on = OnList(night_id=film.night_id, watchlist_id=film.watchlist_id)
    await _open_to(db, reader, on, write=True)
    return film, on


async def _say_changed(db: Database, on: OnList) -> None:
    """Anybody with the night open sees it."""
    if on.night_id is not None:
        await publish(db, on.night_id, "list", {})


@router.get("/movie-list", response_model=MovieListResponse)
async def read_list(
    user: CurrentUser,
    db: Database,
    nightId: uuid.UUID | None = None,
    watchlistId: uuid.UUID | None = None,
) -> MovieListResponse:
    return await _list(db, user, _named(nightId, watchlistId))


@router.post("/movie-list", response_model=MovieListResponse, status_code=status.HTTP_201_CREATED)
async def add_to_list(
    payload: ListAddRequest, user: SignedInUser, db: Database
) -> MovieListResponse:
    """Anybody on the list, any film, owned or not. One already there is upvoted instead."""
    on = _named(payload.nightId, payload.watchlistId)
    await _open_to(db, user, on, write=True)
    try:
        film, already = await add_film(
            db,
            user=user,
            on=on,
            movie_id=payload.movieId,
            tmdb_id=payload.tmdbId,
            title=payload.title,
            year=payload.year,
            poster_path=payload.posterPath,
        )
    except ListRefused as exc:
        raise _refused(exc) from exc
    await _say_changed(db, on)
    await db.commit()
    answer = await _list(db, user, on)
    answer.addedId, answer.alreadyThere = film.id, already
    return answer


@router.put("/movie-list/{film_id}/upvote", response_model=MovieListResponse)
async def upvote(
    film_id: uuid.UUID, payload: UpvoteRequest, user: SignedInUser, db: Database
) -> MovieListResponse:
    _, on = await _film(db, user, film_id)
    try:
        await set_upvote(db, film_id=film_id, user=user, on=payload.on)
    except ListRefused as exc:
        raise _refused(exc) from exc
    await _say_changed(db, on)
    await db.commit()
    return await _list(db, user, on)


@router.delete("/movie-list/{film_id}", response_model=MovieListResponse)
async def remove(film_id: uuid.UUID, user: SignedInUser, db: Database) -> MovieListResponse:
    """Off a watchlist; or off a night, a film that came with a copy and nobody has upvoted
    (AV2, #479). Any other film on a night goes with its last upvote."""
    film, on = await _film(db, user, film_id)
    try:
        await remove_film(db, film=film)
    except ListRefused as exc:
        raise _refused(exc) from exc
    await _say_changed(db, on)
    await db.commit()
    return await _list(db, user, on)


@router.get("/movie-list/ideas", response_model=IdeaListResponse)
async def read_ideas(
    user: CurrentUser,
    db: Database,
    nightId: uuid.UUID | None = None,
    watchlistId: uuid.UUID | None = None,
) -> IdeaListResponse:
    """Ten from the shelf for whoever is stuck, the same all day and different tomorrow."""
    on = _named(nightId, watchlistId)
    await _open_to(db, user, on)
    listed = {film.movie_id for film in (await films_on(db, on)).values()}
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
