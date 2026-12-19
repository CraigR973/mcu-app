"""Collection browse, detail, search, and in-app TMDB identification."""

from __future__ import annotations

import math
import uuid
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal, Protocol, cast

import httpx
import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import asc, desc, exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement
from sqlalchemy.sql.selectable import ScalarSelect

from src.auth import CurrentUser, FullAccessUser
from src.database import get_db
from src.models.collection_item import (
    LOUNGE,
    LOUNGE_SIDES,
    OWNED_LISTING_STATUSES,
    SECTIONS,
    SHELVED_SECTIONS,
    CollectionItem,
    owned_copy,
    shelf_label,
    shelf_noun,
)
from src.models.identify import IdentifyLookup
from src.models.movie import Movie, MovieCredit
from src.models.profile import UserRole
from src.models.valuation import DiscValuation
from src.models.watch_log import WatchLog
from src.routers.valuation import copy_valuation
from src.schemas.collection import EditionSource
from src.schemas.identify import DoubtSource, IdentificationDoubtResponse
from src.schemas.movies import (
    CandidateListResponse,
    CandidateResponse,
    CastResponse,
    CollectionCopyResponse,
    CollectionFacetsResponse,
    CreditResponse,
    DecadeFacetResponse,
    GenreResponse,
    IdentifyMovieRequest,
    LocationResponse,
    MemberCopyPricesResponse,
    MovieDetailResponse,
    MovieListItemResponse,
    MoviePageResponse,
    SearchResponse,
    SectionFacetResponse,
    ShelfFacetResponse,
)
from src.schemas.valuation import CopyValuationResponse
from src.services import search
from src.services.identification import IdentifyError, identify_film
from src.services.identify.doubts import doubted_films, film_page_doubts, in_doubt
from src.services.identify.matcher import Identifier, find_series, match_score
from src.services.identify.titles import parse_title
from src.services.identify.waiting import still_to_identify
from src.services.reviews.read import review_response, reviews_by_movie
from src.services.valuation import CURRENCY, valuations_for_movie, valued_format
from src.tmdb import TMDBClient
from src.tmdb.client import TMDBRefused
from src.tmdb.models import Movie as TmdbMovie
from src.tmdb.models import TvShow

logger = structlog.get_logger()

router = APIRouter(prefix="/api/v1", tags=["movies"])


async def get_tmdb_client() -> AsyncIterator[TMDBClient]:
    async with TMDBClient() as client:
        yield client


TmdbClient = Annotated[TMDBClient, Depends(get_tmdb_client)]
Database = Annotated[AsyncSession, Depends(get_db)]


@dataclass(frozen=True)
class MovieFilters:
    """Every way the collection can be narrowed, in one object.

    It exists because the list endpoint asks the same question twice — once for the
    film count and once for the disc count — and Batch 5 spelled the predicates out
    separately in each. That was survivable with three filters and would be a standing
    invitation to drift with nine.

    Public since Batch 12: a smart collection's stored filter blob is turned into one of
    these and evaluated by :func:`movie_page`, so the saved query and the filter bar
    cannot mean different things.
    """

    genre_id: int | None = None
    #: Batch Y5 (#277): a TMDB keyword the film carries. The Archive offers 9807 as "Film
    #: Noir" with the genres. A film whose keywords were never fetched matches none.
    keyword_id: int | None = None
    year: int | None = None
    format_code: str | None = None
    section: str | None = None
    shelf: str | None = None
    decade_from: int | None = None
    decade_to: int | None = None
    min_rating: float | None = None
    #: Batch T3, snag 2. Minutes, inclusive at both ends.
    runtime_min: int | None = None
    runtime_max: int | None = None
    watched: bool | None = None
    #: Mark's request, 14 Oct: the films still to identify, so he can fix them from their
    #: pages (:func:`still_to_identify`). False is every other film.
    to_identify: bool | None = None
    #: Batch Y4: identified films with an open doubt, so Mark can settle them from their pages
    #: (:func:`in_doubt`). False is every other film.
    in_doubt: bool | None = None
    #: §3.9's spec filters — "Dolby Atmos only", "Dolby Vision 4K only", "Arrow Video",
    #: "Region-free". They read the JSONB Batch 23 fills in from Blu-ray.com, so a
    #: collection with no specs yet answers every one of them with an empty list. That is
    #: correct rather than broken: nothing is known to be Dolby Vision until something has
    #: said so.
    hdr: str | None = None
    audio: str | None = None
    label: str | None = None
    region_free: bool | None = None
    user_id: uuid.UUID | None = None


def _item_predicates(filters: MovieFilters) -> list[ColumnElement[bool]]:
    """Conditions on the disc itself — format and where it is kept."""
    predicates: list[ColumnElement[bool]] = [owned_copy()]
    if filters.format_code is not None:
        predicates.append(CollectionItem.formats.contains([filters.format_code]))
    if filters.section is not None:
        predicates.append(CollectionItem.section == filters.section)
    if filters.shelf is not None:
        predicates.append(CollectionItem.shelf == filters.shelf)
    if filters.hdr is not None:
        # `video_specs -> 'hdr'` is an array of names. Containment rather than a text
        # match, so "HDR10" cannot match a row that only has "HDR10+".
        predicates.append(
            CollectionItem.video_specs["hdr"].contains(func.jsonb_build_array(filters.hdr))
        )
    if filters.audio is not None:
        # `audio_specs` is an array of track objects; containment finds the one whose
        # `format` matches without caring which language or channel layout it is.
        predicates.append(
            CollectionItem.audio_specs.contains(
                func.jsonb_build_array(func.jsonb_build_object("format", filters.audio))
            )
        )
    if filters.label is not None:
        predicates.append(CollectionItem.release_label == filters.label)
    if filters.region_free:
        predicates.append(CollectionItem.region_code == "Free")
    return predicates


def _watched_exists(user_id: uuid.UUID) -> ColumnElement[bool]:
    return exists(
        select(WatchLog.id).where(
            WatchLog.movie_id == Movie.id,
            WatchLog.user_id == user_id,
            WatchLog.deleted_at.is_(None),
        )
    )


def _movie_predicates(filters: MovieFilters) -> list[ColumnElement[bool]]:
    """Conditions on the film — genre, when it came out, how it scored, seen or not."""
    predicates: list[ColumnElement[bool]] = [Movie.deleted_at.is_(None)]
    if filters.genre_id is not None:
        predicates.append(Movie.genre_ids.contains([filters.genre_id]))
    if filters.keyword_id is not None:
        predicates.append(Movie.tmdb_keyword_ids.contains([filters.keyword_id]))
    if filters.year is not None:
        predicates.append(Movie.year == filters.year)
    if filters.decade_from is not None:
        predicates.append(Movie.year >= filters.decade_from)
    if filters.decade_to is not None:
        # Inclusive of the whole decade: "to 1940s" reaches 1949.
        predicates.append(Movie.year <= filters.decade_to + 9)
    if filters.min_rating is not None:
        # A film with no rating is excluded rather than treated as zero. All 757 of
        # them are unidentified, so "rated 7+" quietly meaning "identified and rated
        # 7+" is the only reading that does not overstate what is known.
        predicates.append(Movie.tmdb_rating >= filters.min_rating)
    # Batch T3, snag 2. As with the rating, a film with no runtime is excluded rather than
    # treated as zero: all 366 of them on 2026-09-23 were unidentified, and "under two hours"
    # quietly meaning "known to be under two hours" is the reading that overstates nothing.
    if filters.runtime_min is not None:
        predicates.append(Movie.runtime_minutes >= filters.runtime_min)
    if filters.runtime_max is not None:
        predicates.append(Movie.runtime_minutes <= filters.runtime_max)
    if filters.watched is not None and filters.user_id is not None:
        seen = _watched_exists(filters.user_id)
        predicates.append(seen if filters.watched else ~seen)
    if filters.to_identify is not None:
        waiting = still_to_identify()
        predicates.append(waiting if filters.to_identify else ~waiting)
    if filters.in_doubt is not None:
        doubted = in_doubt()
        predicates.append(doubted if filters.in_doubt else ~doubted)
    return predicates


def _live_copy_exists(filters: MovieFilters) -> ColumnElement[bool]:
    return exists(
        select(CollectionItem.id).where(
            CollectionItem.movie_id == Movie.id,
            *_item_predicates(filters),
        )
    )


def _all_predicates(filters: MovieFilters) -> list[ColumnElement[bool]]:
    """The film-level WHERE: the film matches, and it has a disc that matches."""
    return [*_movie_predicates(filters), _live_copy_exists(filters)]


def _copy_count() -> ScalarSelect[int]:
    return (
        select(func.count(CollectionItem.id))
        .where(
            CollectionItem.movie_id == Movie.id,
            owned_copy(),
        )
        .correlate(Movie)
        .scalar_subquery()
    )


def location_label(section: str | None, shelf: str | None) -> str:
    """Compose the one string every surface uses for a place.

    Built here rather than in each of the three collection views so "Front 2nd" cannot
    become "Front 2nd shelf" in one of them and "Front, 2nd" in another.
    """
    if section is None and shelf is None:
        return "Unfiled"
    if shelf is None:
        return section or "Unfiled"
    return f"{section} {shelf}" if section else f"{shelf} shelf"


async def _locations_by_movie(
    db: AsyncSession, movie_ids: Sequence[uuid.UUID]
) -> dict[uuid.UUID, list[LocationResponse]]:
    """Where each film's live copies are kept.

    One grouped query for the whole page rather than a correlated aggregate per row —
    the page can be the entire 1,857-film catalogue, and this keeps that one index scan
    instead of 1,857 subquery evaluations.
    """
    if not movie_ids:
        return {}
    rows = (
        await db.execute(
            select(CollectionItem.movie_id, CollectionItem.section, CollectionItem.shelf)
            .where(
                CollectionItem.movie_id.in_(movie_ids),
                owned_copy(),
            )
            .group_by(CollectionItem.movie_id, CollectionItem.section, CollectionItem.shelf)
            .order_by(
                CollectionItem.section.asc().nulls_last(),
                CollectionItem.shelf.asc().nulls_last(),
            )
        )
    ).all()
    grouped: dict[uuid.UUID, list[LocationResponse]] = {}
    for movie_id, section, shelf in rows:
        grouped.setdefault(movie_id, []).append(
            LocationResponse(section=section, shelf=shelf, label=location_label(section, shelf))
        )
    return grouped


async def _editions_by_movie(
    db: AsyncSession, movie_ids: Sequence[uuid.UUID]
) -> dict[uuid.UUID, list[str]]:
    """The distinct editions of each film's owned copies — Batch U2.

    One grouped query for the whole page, as :func:`_locations_by_movie` is: fetching each
    film's copies instead would be one query per film across the whole catalogue.
    """
    if not movie_ids:
        return {}
    rows = (
        await db.execute(
            select(CollectionItem.movie_id, CollectionItem.edition)
            .where(
                CollectionItem.movie_id.in_(movie_ids),
                owned_copy(),
                CollectionItem.edition.is_not(None),
            )
            .group_by(CollectionItem.movie_id, CollectionItem.edition)
            .order_by(CollectionItem.edition)
        )
    ).all()
    grouped: dict[uuid.UUID, list[str]] = {}
    for movie_id, edition in rows:
        grouped.setdefault(movie_id, []).append(edition)
    return grouped


async def _set_aside_by_movie(
    db: AsyncSession, movie_ids: Sequence[uuid.UUID]
) -> dict[uuid.UUID, str]:
    """Which of these films are set aside as a TV series or not a film, and as which.

    Mark, 15 Oct: a set-aside film carried the "Identify" badge but never appeared under
    "Still to identify", because the badge read the TMDB id alone. With this, a film is
    flagged exactly when :func:`still_to_identify` lists it: not identified, and not set aside as
    not a film. One query for the whole page.
    """
    if not movie_ids:
        return {}
    rows = (
        await db.execute(
            select(IdentifyLookup.movie_id, IdentifyLookup.set_aside_as).where(
                IdentifyLookup.movie_id.in_(movie_ids), IdentifyLookup.status == "set_aside"
            )
        )
    ).all()
    return {movie_id: kind for movie_id, kind in rows if kind is not None}


async def last_watched_by_movie(
    db: AsyncSession, user_id: uuid.UUID, movie_ids: Sequence[uuid.UUID]
) -> dict[uuid.UUID, date]:
    """When the requesting user last watched each of these films, for those they have.

    A film is *watched* exactly when it has an entry here, so this one grouped query
    answers both ``watched`` and Batch T2's ``lastWatchedAt``.
    """
    if not movie_ids:
        return {}
    rows = await db.execute(
        select(WatchLog.movie_id, func.max(WatchLog.watched_at))
        .where(
            WatchLog.user_id == user_id,
            WatchLog.movie_id.in_(movie_ids),
            WatchLog.deleted_at.is_(None),
        )
        .group_by(WatchLog.movie_id)
    )
    return {movie_id: watched_at for movie_id, watched_at in rows.all()}


class _ListedFilm(Protocol):
    """What a list card reads off a film: a ``Movie``, or a row of :data:`LIST_COLUMNS`."""

    id: uuid.UUID
    title: str
    original_title: str | None
    year: int | None
    poster_path: str | None
    backdrop_path: str | None
    tmdb_rating: Decimal | None
    runtime_minutes: int | None
    best_format_owned: str | None
    best_hdr_owned: str | None
    best_audio_owned: str | None
    tmdb_id: int | None
    tmdb_tv_id: int | None
    media_type: str | None


def _movie_list_item(
    movie: _ListedFilm,
    copy_count: int,
    *,
    locations: list[LocationResponse] | None = None,
    last_watched_at: date | None = None,
    editions: list[str] | None = None,
    set_aside_as: str | None = None,
    in_doubt: bool = False,
) -> MovieListItemResponse:
    return MovieListItemResponse(
        id=movie.id,
        title=movie.title,
        originalTitle=movie.original_title,
        year=movie.year,
        posterPath=movie.poster_path,
        backdropPath=movie.backdrop_path,
        tmdbRating=float(movie.tmdb_rating) if movie.tmdb_rating is not None else None,
        runtimeMinutes=movie.runtime_minutes,
        bestFormatOwned=movie.best_format_owned,
        bestHdrOwned=movie.best_hdr_owned,
        bestAudioOwned=movie.best_audio_owned,
        identified=movie.tmdb_id is not None or movie.tmdb_tv_id is not None,
        setAsideAs=cast(Literal["tv", "not_film"] | None, set_aside_as),
        mediaType=movie.media_type,
        copyCount=copy_count,
        locations=locations or [],
        watched=last_watched_at is not None,
        lastWatchedAt=last_watched_at,
        editions=editions or [],
        inDoubt=in_doubt and movie.tmdb_id is not None,
    )


async def _enrich_list_items(
    db: AsyncSession,
    user_id: uuid.UUID,
    rows: Sequence[tuple[_ListedFilm, int]],
) -> list[MovieListItemResponse]:
    """Attach location, watched state, editions, set-aside state and doubts (Batch Y4) to a
    page of films in five extra queries, whatever the page's size."""
    movie_ids = [movie.id for movie, _ in rows]
    locations = await _locations_by_movie(db, movie_ids)
    last_watched = await last_watched_by_movie(db, user_id, movie_ids)
    editions = await _editions_by_movie(db, movie_ids)
    set_aside = await _set_aside_by_movie(db, movie_ids)
    doubted = await doubted_films(db, movie_ids)
    return [
        _movie_list_item(
            movie,
            copies,
            locations=locations.get(movie.id, []),
            last_watched_at=last_watched.get(movie.id),
            editions=editions.get(movie.id, []),
            set_aside_as=set_aside.get(movie.id),
            in_doubt=movie.id in doubted,
        )
        for movie, copies in rows
    ]


async def _get_live_movie(db: AsyncSession, movie_id: uuid.UUID) -> Movie:
    movie = await db.get(Movie, movie_id)
    if movie is None or movie.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Movie not found")
    return movie


async def _movie_detail(db: AsyncSession, movie: Movie) -> MovieDetailResponse:
    copy_count = int(
        (
            await db.execute(
                select(func.count(CollectionItem.id)).where(
                    CollectionItem.movie_id == movie.id,
                    owned_copy(),
                )
            )
        ).scalar_one()
    )
    credits = (
        (
            await db.execute(
                select(MovieCredit)
                .where(MovieCredit.movie_id == movie.id)
                .order_by(MovieCredit.role, MovieCredit.display_order.asc().nulls_last())
            )
        )
        .scalars()
        .all()
    )

    profile_paths: dict[int, str | None] = {}
    for member in movie.top_cast_summary or []:
        person_id = member.get("tmdb_person_id")
        if isinstance(person_id, int):
            raw_path = member.get("profile_path")
            profile_paths[person_id] = raw_path if isinstance(raw_path, str) else None

    cast_members = [
        CastResponse(
            personName=credit.person_name,
            tmdbPersonId=credit.tmdb_person_id,
            characterName=credit.character_name,
            profilePath=(
                profile_paths.get(credit.tmdb_person_id)
                if credit.tmdb_person_id is not None
                else None
            ),
        )
        for credit in credits
        if credit.role == "cast"
    ]
    crew = [
        CreditResponse(
            personName=credit.person_name,
            tmdbPersonId=credit.tmdb_person_id,
            role=cast(Literal["director", "writer", "producer", "composer"], credit.role),
        )
        for credit in credits
        if credit.role != "cast"
    ]
    genres = [
        GenreResponse(id=genre["id"], name=genre["name"])
        for genre in movie.genres or []
        if isinstance(genre.get("id"), int) and isinstance(genre.get("name"), str)
    ]

    editions = (await _editions_by_movie(db, [movie.id])).get(movie.id, [])
    reviews = (await reviews_by_movie(db, [movie.id])).get(movie.id, [])
    set_aside_as = (await _set_aside_by_movie(db, [movie.id])).get(movie.id)
    doubts = [
        IdentificationDoubtResponse(
            note=shown.doubt.note,
            source=cast(DoubtSource, shown.doubt.source),
            raisedAt=shown.doubt.created_utc,
            doubtId=shown.doubt.id,
            collectionItemId=shown.copy.id if shown.copy is not None else None,
            copyLabel=shown.copy_label,
            evidence=list(shown.doubt.evidence or []),
            proposedTmdbId=shown.doubt.proposed_tmdb_id,
            proposedTitle=shown.proposed_title,
            proposedYear=shown.proposed_year,
            searchHint=shown.doubt.search_hint,
        )
        for shown in (await film_page_doubts(db, movie.id) if movie.tmdb_id is not None else [])
    ]
    return MovieDetailResponse(
        **_movie_list_item(
            movie, copy_count, editions=editions, set_aside_as=set_aside_as, in_doubt=bool(doubts)
        ).model_dump(),
        imdbId=movie.imdb_id,
        overview=movie.overview,
        tagline=movie.tagline,
        genres=genres,
        cast=cast_members,
        crew=crew,
        trailerKey=movie.trailer_key,
        letterboxdSlug=movie.letterboxd_slug,
        reviews=[review_response(row) for row in reviews],
        identificationDoubt=doubts[0] if doubts else None,
        identificationDoubts=doubts,
    )


def _validate_decade(value: int | None, name: str) -> int | None:
    if value is not None and value % 10 != 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"{name} must be the first year of a decade, such as 1940",
        )
    return value


#: The columns a list card reads (`_movie_list_item`), and no others (Batch X12b, UX48-07).
#: The Archive asks for every film at once, and whole rows were 5.4 MB of the database's 1,927
#: films, 3.0 MB of it the search column the list never shows. Selected as columns, not as
#: ``Movie`` objects: a half-loaded object in the session would break the next thing that
#: read another of its columns, which an async session refuses to lazy-load. Anything else a
#: card needs is added here first.
LIST_COLUMNS = (
    Movie.id,
    Movie.title,
    Movie.original_title,
    Movie.year,
    Movie.poster_path,
    Movie.backdrop_path,
    Movie.tmdb_rating,
    Movie.runtime_minutes,
    Movie.best_format_owned,
    Movie.best_hdr_owned,
    Movie.best_audio_owned,
    Movie.tmdb_id,
    Movie.tmdb_tv_id,
    Movie.media_type,
)


async def movie_page(
    db: AsyncSession,
    *,
    viewer_id: uuid.UUID,
    filters: MovieFilters,
    sort_by: Literal["title", "year", "rating"] = "title",
    order: Literal["asc", "desc"] = "asc",
    page: int = 1,
    per_page: int = 60,
) -> MoviePageResponse:
    """One page of the collection under one set of filters.

    Extracted from :func:`list_movies` in Batch 12 so a smart collection evaluates
    through the *same* code path as the filter bar. §3.23 stores a saved collection as a
    JSONB filter blob; if that blob were turned into predicates anywhere but here, a
    saved "Unwatched 4Ks from the 2010s" could quietly stop agreeing with the same
    filters typed by hand, and nothing would report it. There is one predicate builder,
    so there is nothing to drift.

    ``viewer_id`` overrides whatever the caller put in ``filters`` — the watched facet
    and the per-row ``watched`` flag must be about the same person, and the one way to
    guarantee that is to not let them be supplied separately.
    """
    filters = replace(filters, user_id=viewer_id)
    predicates = _all_predicates(filters)

    total_movies = int(
        (await db.execute(select(func.count(Movie.id)).where(*predicates))).scalar_one()
    )

    # The disc count answers a different question from the film count — "how many
    # objects match" rather than "how many titles" — so it counts items directly
    # rather than reusing the EXISTS.
    total_items = int(
        (
            await db.execute(
                select(func.count(CollectionItem.id))
                .join(Movie, Movie.id == CollectionItem.movie_id)
                .where(*_item_predicates(filters), *_movie_predicates(filters))
            )
        ).scalar_one()
    )

    sort_column = {
        "title": func.lower(Movie.title),
        "year": Movie.year,
        "rating": Movie.tmdb_rating,
    }[sort_by]
    direction = asc if order == "asc" else desc
    copy_count = _copy_count().label("copy_count")
    rows = (
        await db.execute(
            select(*LIST_COLUMNS, copy_count)
            .where(*predicates)
            .order_by(direction(sort_column).nulls_last(), asc(func.lower(Movie.title)))
            .offset((page - 1) * per_page)
            .limit(per_page)
        )
    ).all()

    return MoviePageResponse(
        items=await _enrich_list_items(db, viewer_id, [(row, int(row.copy_count)) for row in rows]),
        totalMovies=total_movies,
        totalItems=total_items,
        page=page,
        perPage=per_page,
        pages=math.ceil(total_movies / per_page),
    )


@router.get("/movies", response_model=MoviePageResponse)
async def list_movies(
    user: CurrentUser,
    db: Database,
    page: Annotated[int, Query(ge=1)] = 1,
    # The virtualised collection views request the complete ~2,000-film catalogue so
    # their scroll range represents every owned film, while callers that want ordinary
    # pagination can still choose a smaller page size.
    per_page: Annotated[int, Query(alias="perPage", ge=1, le=2000)] = 60,
    genre_id: Annotated[int | None, Query(alias="genreId", gt=0)] = None,
    keyword_id: Annotated[int | None, Query(alias="keywordId", gt=0)] = None,
    year: Annotated[int | None, Query(ge=1870, le=2200)] = None,
    format_code: Annotated[str | None, Query(alias="format", min_length=1, max_length=50)] = None,
    section: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    shelf: Annotated[str | None, Query(min_length=1, max_length=50)] = None,
    decade_from: Annotated[int | None, Query(alias="decadeFrom", ge=1870, le=2200)] = None,
    decade_to: Annotated[int | None, Query(alias="decadeTo", ge=1870, le=2200)] = None,
    min_rating: Annotated[float | None, Query(alias="minRating", ge=0, le=10)] = None,
    runtime_min: Annotated[int | None, Query(alias="runtimeMin", ge=1, le=1000)] = None,
    runtime_max: Annotated[int | None, Query(alias="runtimeMax", ge=1, le=1000)] = None,
    watched: Annotated[bool | None, Query()] = None,
    to_identify: Annotated[bool | None, Query(alias="toIdentify")] = None,
    in_doubt: Annotated[bool | None, Query(alias="inDoubt")] = None,
    # §3.9. Plain query parameters, so a filtered view is a URL somebody can bookmark —
    # which is what the phase asks for in as many words.
    hdr: Annotated[str | None, Query(min_length=1, max_length=40)] = None,
    audio: Annotated[str | None, Query(min_length=1, max_length=40)] = None,
    label: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    region_free: Annotated[bool | None, Query(alias="regionFree")] = None,
    sort_by: Annotated[Literal["title", "year", "rating"], Query(alias="sort")] = "title",
    order: Literal["asc", "desc"] = "asc",
) -> MoviePageResponse:
    if section is not None and section not in SECTIONS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unknown section. Expected one of: {', '.join(SECTIONS)}",
        )
    decade_from = _validate_decade(decade_from, "decadeFrom")
    decade_to = _validate_decade(decade_to, "decadeTo")
    if decade_from is not None and decade_to is not None and decade_from > decade_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="decadeFrom must not be later than decadeTo",
        )
    if runtime_min is not None and runtime_max is not None and runtime_min > runtime_max:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="runtimeMin must not be more than runtimeMax",
        )

    filters = MovieFilters(
        genre_id=genre_id,
        keyword_id=keyword_id,
        year=year,
        format_code=format_code,
        section=section,
        shelf=shelf,
        decade_from=decade_from,
        decade_to=decade_to,
        min_rating=min_rating,
        runtime_min=runtime_min,
        runtime_max=runtime_max,
        watched=watched,
        to_identify=to_identify,
        in_doubt=in_doubt,
        hdr=hdr,
        audio=audio,
        label=label,
        region_free=region_free,
        user_id=user.id,
    )
    return await movie_page(
        db,
        viewer_id=user.id,
        filters=filters,
        sort_by=sort_by,
        order=order,
        page=page,
        per_page=per_page,
    )


def _shelf_facets(
    section: str, rows: list[tuple[str | None, int, int]]
) -> list[ShelfFacetResponse]:
    """One section's shelves, or the Lounge's sides, with what each holds.

    Front's and Back's shelves are read from the data. The Lounge's two sides are a fixed
    pair (Mark, 14 Oct), offered even while one holds nothing, and any other value a typed
    location gave it follows them. Every other section is one undivided space.
    """
    counts = {shelf: (items, movies) for shelf, items, movies in rows if shelf is not None}
    if section == LOUNGE:
        names = [*LOUNGE_SIDES, *sorted(name for name in counts if name not in LOUNGE_SIDES)]
    elif section in SHELVED_SECTIONS:
        names = sorted(counts)
    else:
        return []
    return [
        ShelfFacetResponse(
            shelf=name,
            label=shelf_label(section, name),
            itemCount=counts.get(name, (0, 0))[0],
            movieCount=counts.get(name, (0, 0))[1],
        )
        for name in names
    ]


@router.get("/collection/facets", response_model=CollectionFacetsResponse)
async def get_collection_facets(_user: CurrentUser, db: Database) -> CollectionFacetsResponse:
    """The vocabulary the filter bar offers, counted from the data.

    Serving it rather than hard-coding it is what keeps the shelf picker honest: it can
    never offer "Front 7th" because no such shelf exists, and it cannot miss a shelf
    that a newly added disc has just created. Genres and formats stay static in the web
    app because those are closed vocabularies; where 1,857 discs actually live is not.
    """
    rows = (
        await db.execute(
            select(
                CollectionItem.section,
                CollectionItem.shelf,
                func.count(CollectionItem.id),
                func.count(func.distinct(CollectionItem.movie_id)),
            )
            .join(Movie, Movie.id == CollectionItem.movie_id)
            .where(owned_copy(), Movie.deleted_at.is_(None))
            .group_by(CollectionItem.section, CollectionItem.shelf)
        )
    ).all()

    unsectioned = sum(items for sec, _shelf, items, _movies in rows if sec is None)
    by_section: dict[str, list[tuple[str | None, int, int]]] = {}
    for sec, shelf, items, movies in rows:
        if sec is None:
            continue
        by_section.setdefault(sec, []).append((shelf, int(items), int(movies)))

    # SECTIONS order, not count order or alphabetical: the five §3.4 areas first and
    # the cabinets after, which is how the shelves are laid out in the room.
    sections = [
        SectionFacetResponse(
            section=name,
            itemCount=sum(items for _shelf, items, _movies in by_section[name]),
            movieCount=sum(movies for _shelf, _items, movies in by_section[name]),
            shelves=_shelf_facets(name, by_section[name]),
            shelfNoun=shelf_noun(name),
        )
        for name in SECTIONS
        if name in by_section
    ]

    decade = (func.floor(Movie.year / 10) * 10).label("decade")
    decade_rows = (
        await db.execute(
            select(decade, func.count(Movie.id))
            .where(
                Movie.deleted_at.is_(None),
                Movie.year.is_not(None),
                _live_copy_exists(MovieFilters()),
            )
            .group_by(decade)
            .order_by(decade)
        )
    ).all()

    undated = int(
        (
            await db.execute(
                select(func.count(Movie.id)).where(
                    Movie.deleted_at.is_(None),
                    Movie.year.is_(None),
                    _live_copy_exists(MovieFilters()),
                )
            )
        ).scalar_one()
    )

    to_identify = int(
        (
            await db.execute(
                select(func.count(Movie.id)).where(*_all_predicates(MovieFilters(to_identify=True)))
            )
        ).scalar_one()
    )

    in_doubt_count = int(
        (
            await db.execute(
                select(func.count(Movie.id)).where(*_all_predicates(MovieFilters(in_doubt=True)))
            )
        ).scalar_one()
    )

    # Batch T7: the spec filters hide while nothing could match them (#154's rule).
    with_specs = int(
        (
            await db.execute(
                select(func.count(CollectionItem.id)).where(
                    owned_copy(), CollectionItem.specs_source_url.is_not(None)
                )
            )
        ).scalar_one()
    )

    return CollectionFacetsResponse(
        sections=sections,
        unsectionedItemCount=int(unsectioned),
        decades=[
            DecadeFacetResponse(decade=int(value), movieCount=int(count))
            for value, count in decade_rows
        ],
        undatedMovieCount=undated,
        discsWithSpecs=with_specs,
        allSections=list(SECTIONS),
        toIdentifyMovieCount=to_identify,
        inDoubtMovieCount=in_doubt_count,
    )


@router.get("/movies/{movie_id}", response_model=MovieDetailResponse)
async def get_movie(movie_id: uuid.UUID, _user: CurrentUser, db: Database) -> MovieDetailResponse:
    return await _movie_detail(db, await _get_live_movie(db, movie_id))


@router.get("/movies/{movie_id}/copies", response_model=list[CollectionCopyResponse])
async def get_movie_copies(
    movie_id: uuid.UUID,
    user: CurrentUser,
    db: Database,
    include_sold: Annotated[bool, Query(alias="includeSold")] = False,
) -> list[CollectionCopyResponse]:
    """The discs owned for this film — and, on request, the ones that have gone.

    **`includeSold` exists so §4.4's "removes from active views" does not mean
    "unreachable".** A sold disc keeps its row (`collection.update_listing_status`
    explains why it is not soft-deleted), and this is the one surface that can show it:
    everywhere else, "owned" is what the word means. Default false, so every existing
    caller keeps the active view it already had.
    """
    await _get_live_movie(db, movie_id)
    ownership = CollectionItem.deleted_at.is_(None) if include_sold else owned_copy()
    copies = (
        (
            await db.execute(
                select(CollectionItem)
                .where(
                    CollectionItem.movie_id == movie_id,
                    ownership,
                )
                .order_by(CollectionItem.created_at, CollectionItem.id)
            )
        )
        .scalars()
        .all()
    )
    prices = await valuations_for_movie(db, movie_id)
    member = user.role == UserRole.member
    results: list[CollectionCopyResponse] = []
    for copy in copies:
        paid = str(copy.purchase_price) if copy.purchase_price is not None else None
        valuation = _copy_valuation(prices, copy.formats)
        member_prices = (
            MemberCopyPricesResponse(
                paid=paid,
                estimatedValue=valuation.price if valuation else None,
                currency=valuation.currency if valuation else CURRENCY,
            )
            if member and copy.listing_status in OWNED_LISTING_STATUSES
            else None
        )
        results.append(
            CollectionCopyResponse(
                id=copy.id,
                formats=copy.formats,
                location=copy.location,
                section=copy.section,
                shelf=copy.shelf,
                subCategory=copy.sub_category,
                edition=copy.edition,
                editionSource=cast(EditionSource, copy.edition_source),
                notes=copy.notes,
                purchasePrice=None if member else paid,
                purchaseSource=copy.purchase_source,
                purchaseDate=copy.purchase_date,
                condition=copy.condition,
                hasPlaybackIssues=copy.has_playback_issues,
                playbackNotes=copy.playback_notes,
                videoSpecs=copy.video_specs,
                audioSpecs=copy.audio_specs,
                specialFeatures=copy.special_features,
                regionCode=copy.region_code,
                releaseLabel=copy.release_label,
                listingStatus=copy.listing_status,
                ebayListingUrl=copy.ebay_listing_url,
                listingPrice=(str(copy.listing_price) if copy.listing_price is not None else None),
                updatedAt=copy.updated_at,
                valuation=None if member else valuation,
                memberPrices=member_prices,
            )
        )
    return results


def _copy_valuation(
    prices: dict[str, DiscValuation], formats: list[str]
) -> CopyValuationResponse | None:
    """Batch T6: a disc's stored price is its film's, on the format it is valued as."""
    code = valued_format(formats)
    stored = prices.get(code) if code else None
    return copy_valuation(stored) if stored else None


@router.get("/search", response_model=SearchResponse)
async def search_movies(
    user: CurrentUser,
    db: Database,
    q: Annotated[str, Query(min_length=2, max_length=200)],
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> SearchResponse:
    query = q.strip()
    if len(query) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Query too short",
        )

    # AE7 (#355): a title first (the same, then starting so, then close), then a person, then
    # the full-text match, as `services.search` ranks them.
    statement = search.ranked(query, Movie.deleted_at.is_(None), _live_copy_exists(MovieFilters()))
    copy_count = _copy_count().label("copy_count")
    total_matches = func.count(Movie.id).over().label("total_matches")
    rows = (await db.execute(statement.add_columns(copy_count, total_matches).limit(limit))).all()
    return SearchResponse(
        items=await _enrich_list_items(db, user.id, [(row[0], int(row[4])) for row in rows]),
        query=query,
        total=int(rows[0][5]) if rows else 0,
    )


@router.get("/movies/{movie_id}/candidates", response_model=CandidateListResponse)
async def get_movie_candidates(
    movie_id: uuid.UUID,
    _user: CurrentUser,
    db: Database,
    tmdb: TmdbClient,
    query: Annotated[str | None, Query(min_length=1, max_length=500)] = None,
) -> CandidateListResponse:
    movie = await _get_live_movie(db, movie_id)
    search_title = query.strip() if query is not None else movie.title
    if not search_title:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Query is empty",
        )
    # X9 (CT46-01): ranked by T9's rule, not ``MatchingEngine``'s score, which put a 0-vote
    # namesake written without "The" above the real film.
    parsed = parse_title(search_title)
    try:
        ranked = await Identifier(tmdb).candidates_for(parsed)
    except (httpx.HTTPError, TMDBRefused) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="TMDB search is temporarily unavailable",
        ) from exc
    series = await _series_candidates(tmdb, search_title)

    return CandidateListResponse(
        movieId=movie.id,
        title=movie.title,
        query=parsed.first_reading or search_title,
        candidates=[
            CandidateResponse(
                tmdbId=candidate.tmdb_id,
                title=candidate.title,
                year=candidate.year,
                overview=candidate.overview,
                posterPath=candidate.poster_path,
                confidence=match_score(fitted.match.ratio, parsed.year, candidate.year),
                titleSimilarity=fitted.match.ratio,
            )
            for candidate, fitted in ranked[:FILM_CANDIDATES]
        ],
        seriesCandidates=series,
    )


#: Films and series offered. TMDB answers 20 a page; the panel has room for five of each.
FILM_CANDIDATES = 5
SERIES_CANDIDATES = 5


async def _series_candidates(tmdb: TMDBClient, title: str) -> list[CandidateResponse]:
    """TMDB's series for the same title, ranked by T9's rule — Batches Y3 and X9, over two
    pages since Y5 (:func:`find_series`).

    A failure here leaves the films to answer on their own: the series are the extra, and the
    film search has just reached TMDB.
    """
    try:
        parsed, ranked = await find_series(tmdb, title, limit=SERIES_CANDIDATES)
    except (httpx.HTTPError, TMDBRefused):
        logger.warning("tmdb_series_search_unavailable", query=title)
        return []
    return [
        CandidateResponse(
            tmdbId=show.id,
            mediaType="tv",
            title=show.name,
            year=show.year,
            overview=show.overview or "",
            posterPath=show.poster_path,
            confidence=match_score(match.ratio, parsed.year, show.year),
            titleSimilarity=match.ratio,
        )
        for show, match in ranked
    ]


@router.post("/movies/{movie_id}/identify", response_model=MovieDetailResponse)
async def identify_movie(
    movie_id: uuid.UUID,
    payload: IdentifyMovieRequest,
    user: FullAccessUser,
    db: Database,
    tmdb: TmdbClient,
) -> MovieDetailResponse:
    source = await _get_live_movie(db, movie_id)
    series = payload.mediaType == "tv"
    tmdb_movie: TmdbMovie | TvShow
    try:
        # Batch Y3: a series is fetched from TMDB's series index, by its own id.
        if series:
            tmdb_movie = await tmdb.get_tv_full(payload.tmdbId)
        else:
            tmdb_movie = await tmdb.get_movie_full(payload.tmdbId)
    except httpx.HTTPError as exc:
        code = (
            status.HTTP_404_NOT_FOUND
            if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code == 404
            else status.HTTP_502_BAD_GATEWAY
        )
        noun = "series" if series else "movie"
        raise HTTPException(status_code=code, detail=f"TMDB {noun} could not be loaded") from exc

    # Batch S8 moved the body to `services/identification.py` so an import script can
    # reuse it. The commit moved out with it — the service flushes, the caller decides
    # when to commit. Batch T9 audits it, as every identification now is, keeps the old
    # title for the collection refresh, and lets it be undone from the Identify films page.
    # A pick here that merges two films still merges them, as it always has.
    try:
        identified = await identify_film(
            db, source, tmdb_movie, by=user.id, how="film_page", allow_merge=True
        )
    except IdentifyError as exc:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    target = identified.film
    await db.commit()
    await db.refresh(target)
    return await _movie_detail(db, target)
