"""The doubtful Letterboxd diary as one-tap questions — AI3 (#406), amending AD1 (#351).

The diary backfill of 12 Nov left entries and corrections it could not settle by rule (#369;
X5, #269). On 11 Dec the 13 that had become plain were written at the owner's word; the other 82
are asked of their own person, one card each:

- ``diary_entry``: a diary line no watch records. Its choices are up to three films (title, year,
  director) and "None of these". **A film's tap writes the watch**, keyed to its Letterboxd
  viewing id, with the line's date, rating and rewatch flag. A film the catalogue lacks is added
  from TMDB first, as the backfill adds one (``film_for_tmdb_id``).
- ``diary_correction``: a recorded watch that may sit on the wrong film of its name. **A film's
  tap moves the watch** to it; "None of these" leaves it where it is.

**The one departure from AD1's rule that an answer only records, for these two kinds only.** A
diary question leaves no catalogue work for anyone to do later, and only the person whose diary
it is can say which film it was. Each tap is audited to that person.

**Nothing is written twice.** A viewing id is unique per person (migration 031); a repeated tap
or an offline replay is answered from the row as it stands (the router's revision check); and a
question whose watch is recorded, or whose answer is "None of these", reads ``resolved`` and takes
no other answer.

``src.scripts.seed_diary_questions`` writes the questions from the private export on the Mac, at
the owner's word. Seeding sends no push: the questions wait in Needs you.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any, Protocol

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.admin_action import AdminAction
from src.models.assigned_review import AssignedReview
from src.models.movie import Movie, MovieCredit
from src.models.profile import Profile
from src.models.watch_log import WatchLog
from src.services.film_rows import held_row, make_row
from src.services.letterboxd.importer import ImportReport, film_for_tmdb_id
from src.services.letterboxd.matcher import build_index
from src.tmdb.models import Movie as TmdbMovie
from src.tmdb.models import SearchResults, TvSearchResults, TvShow

ENTRY = "diary_entry"
CORRECTION = "diary_correction"
DIARY_KINDS = frozenset({ENTRY, CORRECTION})
#: A film's answer names its place in the row's own words; three at most fit one card.
FILM_CHOICES = ("film1", "film2", "film3")
NONE = "none"
NONE_LABEL = "None of these"

#: Where an entry's question points: no row holds a diary line, so its target is made from the
#: person and the viewing id, the same two that key the watch. Seeding the same entry twice
#: meets the table's one-question-per-target index instead of asking twice.
_ENTRY_NAMESPACE = uuid.UUID("5f0c1d2e-3a4b-4c5d-8e6f-406a13d1a201")


class Details(Protocol):
    """What adding a chosen film or series needs of TMDB. :class:`~src.tmdb.TMDBClient` is one."""

    async def get_movie_full(self, movie_id: int, language: str = ...) -> TmdbMovie: ...

    async def get_tv_full(self, tv_id: int, language: str = ...) -> TvShow: ...


def entry_target(user_id: uuid.UUID, viewing_id: str) -> uuid.UUID:
    return uuid.uuid5(_ENTRY_NAMESPACE, f"{user_id}:{viewing_id}")


@dataclass(frozen=True)
class Film:
    """One film a card offers: the catalogue's row when it has the film, else TMDB's id. A diary
    line TMDB knows only as a TV series offers the series (``tmdb_tv_id``)."""

    title: str
    year: int | None
    director: str | None
    movie_id: uuid.UUID | None
    tmdb_id: int | None
    tmdb_tv_id: int | None = None

    @property
    def name(self) -> str:
        return f"{self.title} ({self.year})" if self.year else self.title

    @property
    def label(self) -> str:
        if self.director:
            return f"{self.name}, {self.director}"
        return f"{self.name}, TV series" if self.tmdb_tv_id else self.name


@dataclass(frozen=True)
class DiaryLine:
    """A diary entry as Letterboxd logged it."""

    viewing_id: str
    watched: date
    title: str
    year: int | None
    rating: Decimal | None
    rewatch: bool

    @property
    def logged(self) -> str:
        return f"{self.title} ({self.year})" if self.year else self.title


def day(value: date) -> str:
    return f"{value.day} {value:%b %Y}"


def _how(line: DiaryLine) -> str:
    rating = f"rated {line.rating.normalize():f}" if line.rating is not None else ""
    parts = [part for part in (rating, "a rewatch" if line.rewatch else "") if part]
    return f" ({', '.join(parts)})" if parts else ""


def choice_fields(film: Film) -> dict[str, Any]:
    """A film as a card's choice holds it, but for its place."""
    return {
        "label": film.label,
        "movieId": str(film.movie_id) if film.movie_id else None,
        "tmdbId": film.tmdb_id,
        "tmdbTvId": film.tmdb_tv_id,
        "title": film.title,
        "year": film.year,
    }


def _choices(films: Sequence[Film]) -> list[dict[str, Any]]:
    if not 1 <= len(films) <= len(FILM_CHOICES):
        raise ValueError(f"A diary question offers one to three films, not {len(films)}")
    return [
        {"value": value, **choice_fields(film)}
        for value, film in zip(FILM_CHOICES, films, strict=False)
    ] + [{"value": NONE, "label": NONE_LABEL}]


def _same_film(one: dict[str, Any], other: dict[str, Any]) -> bool:
    if one.get("tmdbTvId") is not None or other.get("tmdbTvId") is not None:
        return bool(one.get("tmdbTvId") == other.get("tmdbTvId"))
    if one.get("tmdbId") is not None or other.get("tmdbId") is not None:
        return bool(one.get("tmdbId") == other.get("tmdbId"))
    return bool(one.get("movieId") and one.get("movieId") == other.get("movieId"))


def offering_first(
    choices: Sequence[dict[str, Any]], first: dict[str, Any]
) -> list[dict[str, Any]]:
    """A card's choices with ``first`` offered first, then the films it offered before, and "None
    of these" last: three films at most, each named again by its place — AI5 (#407)."""
    films = [first] + [
        choice for choice in choices if choice["value"] != NONE and not _same_film(choice, first)
    ]
    kept = [
        {"value": place, **{key: value for key, value in film.items() if key != "value"}}
        for place, film in zip(FILM_CHOICES, films, strict=False)
    ]
    return kept + [{"value": NONE, "label": NONE_LABEL}]


@dataclass(frozen=True)
class Question:
    """One question as seeding writes it."""

    kind: str
    assigned_to: uuid.UUID
    target_id: uuid.UUID
    snapshot: dict[str, Any]
    wording: dict[str, Any]


def entry_question(user_id: uuid.UUID, line: DiaryLine, films: Sequence[Film]) -> Question:
    snapshot = {
        "userId": str(user_id),
        "viewingId": line.viewing_id,
        "watched": line.watched.isoformat(),
        "title": line.title,
        "year": line.year,
        "rating": str(line.rating) if line.rating is not None else None,
        "rewatch": line.rewatch,
    }
    wording = {
        "title": f"{line.logged} in your diary",
        "question": f"Which film did you log on {day(line.watched)}{_how(line)}?",
        "evidence": (
            "More than one film has this name, so the diary import left this watch out. "
            "Tap the film and the watch is recorded on it; None of these records nothing."
        ),
        "choices": _choices(films),
    }
    return Question(ENTRY, user_id, entry_target(user_id, line.viewing_id), snapshot, wording)


def correction_question(
    user_id: uuid.UUID, watch_id: uuid.UUID, line: DiaryLine, on: Film, films: Sequence[Film]
) -> Question:
    snapshot = {
        "userId": str(user_id),
        "watchId": str(watch_id),
        "viewingId": line.viewing_id,
        "watched": line.watched.isoformat(),
        "title": line.title,
        "year": line.year,
        "movieId": str(on.movie_id),
        "tmdbId": on.tmdb_id,
    }
    wording = {
        "title": f"{line.logged} in your diary",
        "question": (
            f"Your watch on {day(line.watched)} is recorded as {on.name}. Which film was it?"
        ),
        "evidence": (
            f"Your diary logged it as {line.logged}, another year. Tap the film and the watch "
            f"moves to it; None of these leaves it on {on.name}."
        ),
        "choices": _choices(films),
    }
    return Question(CORRECTION, user_id, watch_id, snapshot, wording)


class FilmSource(Protocol):
    """What offering films asks of TMDB. :class:`~src.tmdb.TMDBClient` is one."""

    async def get_movie_full(self, movie_id: int, language: str = ...) -> TmdbMovie: ...

    async def search_movie(
        self,
        query: str,
        year: int | None = ...,
        page: int = ...,
        language: str = ...,
        include_adult: bool = ...,
    ) -> SearchResults: ...

    async def search_tv(
        self, query: str, page: int = ..., language: str = ...
    ) -> TvSearchResults: ...


def release_year(release_date: str | None) -> int | None:
    return int(release_date[:4]) if release_date and release_date[:4].isdigit() else None


async def director_of(db: AsyncSession, movie_id: uuid.UUID) -> str | None:
    name: str | None = await db.scalar(
        select(MovieCredit.person_name)
        .where(MovieCredit.movie_id == movie_id, MovieCredit.role == "director")
        .order_by(MovieCredit.person_name)
        .limit(1)
    )
    return name


async def offered(db: AsyncSession, tmdb: FilmSource, tmdb_id: int) -> Film:
    """A film as a card offers it: the catalogue's row when it has the film, else TMDB's."""
    movie: Movie | None = await db.scalar(
        select(Movie).where(Movie.tmdb_id == tmdb_id, Movie.deleted_at.is_(None))
    )
    if movie is not None:
        return Film(
            movie.title, movie.year, await director_of(db, movie.id), movie.id, movie.tmdb_id
        )
    details = await tmdb.get_movie_full(tmdb_id)
    crew = details.credits.crew if details.credits else []
    director = next((member.name for member in crew if member.job == "Director"), None)
    return Film(details.title, release_year(details.release_date), director, None, tmdb_id)


async def series_offered(db: AsyncSession, tmdb: FilmSource, title: str, year: int) -> list[Film]:
    """The TV series TMDB holds of a diary line's title and year: what the review found for a
    line Letterboxd logged that TMDB lists only as a series (7 of Craig's, 11 Dec)."""
    found = await tmdb.search_tv(title)
    films = []
    for hit in found.results:
        if release_year(hit.first_air_date) != year:
            continue
        held = await held_row(db, tmdb_tv_id=hit.id)
        live = held if held is not None and held.deleted_at is None else None
        films.append(Film(hit.name, year, None, live.id if live else None, None, tmdb_tv_id=hit.id))
    return films[: len(FILM_CHOICES)]


def _conflict(detail: str) -> HTTPException:
    return HTTPException(409, detail)


async def _recorded(db: AsyncSession, user_id: uuid.UUID, viewing_id: str) -> WatchLog | None:
    """The person's watch of this viewing, live or in the Trash: either way it is recorded."""
    watch: WatchLog | None = await db.scalar(
        select(WatchLog).where(
            WatchLog.user_id == user_id, WatchLog.letterboxd_viewing_id == viewing_id
        )
    )
    return watch


async def context(
    db: AsyncSession, row: AssignedReview, *, lock: bool = False
) -> tuple[dict[str, Any], bool]:
    """What the question asks about now, and whether it is settled, as the other kinds' context.

    An entry cannot change: its line is the diary's. It is settled once the person's watch of
    the viewing is recorded, by its tap or any other way. A correction reads its watch's film:
    still the one it was asked about, it waits; on another (the film its tap chose, or one its
    person or the app moved it to) or deleted, nothing is left to ask, so it is settled too. A
    diary question is never the admin's move, so no one but its person need read it (#406).

    Only the film is compared, never the watch's own TMDB id: most watches carry none (1,682 of
    2,318 differ from their film's on 12 Dec, the four corrections' among them).
    """
    if row.kind == ENTRY:
        recorded = await _recorded(db, row.assigned_to, row.snapshot["viewingId"])
        return row.snapshot, recorded is not None
    query = select(WatchLog).where(WatchLog.id == row.target_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    watch = await db.scalar(query)
    if watch is None or watch.deleted_at is not None:
        return row.snapshot, True
    current = {**row.snapshot, "movieId": str(watch.movie_id)}
    return current, current != row.snapshot


def settled_by_answer(row: AssignedReview) -> bool:
    """ "None of these" settles a diary question: there is nothing to write, now or later."""
    return row.kind in DIARY_KINDS and row.answer == NONE


def film_on(row: AssignedReview, current: dict[str, Any]) -> uuid.UUID | None:
    """The film a card links to: a correction's watch's film; an entry has none yet."""
    return uuid.UUID(current["movieId"]) if row.kind == CORRECTION else None


async def _series(db: AsyncSession, tv_id: int, tmdb: Details | None) -> Movie:
    """The chosen series' row: the live one, or a new one from TMDB as the add form makes it."""
    held = await held_row(db, tmdb_tv_id=tv_id)
    if held is not None and held.deleted_at is None:
        return held
    if held is not None:
        raise _conflict("That series is in the Trash. Ask Craig to restore it, or choose another.")
    if tmdb is None:
        raise _conflict("TMDB is not set up, so the series cannot be added. Try again later.")
    return await make_row(db, await tmdb.get_tv_full(tv_id))


async def _film(db: AsyncSession, choice: dict[str, Any], tmdb: Details | None) -> Movie:
    """The chosen film's row: the one seeded, or the live row with its TMDB id, or a new row
    from TMDB as the diary backfill makes one."""
    if choice.get("movieId"):
        movie = await db.get(Movie, uuid.UUID(choice["movieId"]))
        if movie is not None and movie.deleted_at is None:
            return movie
    if choice.get("tmdbTvId") is not None:
        return await _series(db, int(choice["tmdbTvId"]), tmdb)
    tmdb_id = choice.get("tmdbId")
    if tmdb_id is None:
        raise _conflict("That film is no longer in the catalogue. Ask Craig to look at it.")
    live: Movie | None = await db.scalar(
        select(Movie).where(Movie.tmdb_id == tmdb_id, Movie.deleted_at.is_(None))
    )
    if live is not None:
        return live
    added = await film_for_tmdb_id(
        db,
        tmdb_id=tmdb_id,
        title=choice["title"],
        year=choice.get("year"),
        index=build_index([]),
        tmdb=tmdb,
        report=ImportReport(dry_run=False),
    )
    if added is None:
        raise _conflict("That film is in the Trash. Ask Craig to restore it, or choose another.")
    return added


async def record(
    db: AsyncSession, row: AssignedReview, answer: str, tmdb: Details | None
) -> dict[str, Any]:
    """Write what a film's tap means: the watch for an entry, the move for a correction. The
    caller holds the question's lock and has checked it is neither settled nor changed. Returns
    what was written, for the answer's audit row."""
    choice = next(choice for choice in (row.wording or {})["choices"] if choice["value"] == answer)
    movie = await _film(db, choice, tmdb)
    tmdb_id = choice.get("tmdbId") or movie.tmdb_id
    snapshot = row.snapshot
    if row.kind == ENTRY:
        watch_id = uuid.uuid4()
        written = await db.scalar(
            insert(WatchLog)
            .values(
                id=watch_id,
                movie_id=movie.id,
                user_id=row.assigned_to,
                watched_at=date.fromisoformat(snapshot["watched"]),
                is_rewatch=bool(snapshot["rewatch"]),
                personal_rating=Decimal(snapshot["rating"]) if snapshot["rating"] else None,
                letterboxd_viewing_id=snapshot["viewingId"],
                tmdb_id=tmdb_id,
            )
            .on_conflict_do_nothing()
            .returning(WatchLog.id)
        )
        if written is None:
            # Recorded since the lock was taken (the diary feed): the question is settled.
            raise _conflict("This watch is already recorded.")
        return {"recorded": {"watchId": str(watch_id), "movieId": str(movie.id), "tmdbId": tmdb_id}}
    watch = await db.get(WatchLog, row.target_id)
    assert watch is not None  # context(lock=True) has just read it
    before = {"movieId": str(watch.movie_id), "tmdbId": watch.tmdb_id}
    watch.movie_id = movie.id
    watch.tmdb_id = tmdb_id
    return {
        "moved": {
            "watchId": str(watch.id),
            "from": before,
            "to": {"movieId": str(movie.id), "tmdbId": tmdb_id},
        }
    }


@dataclass
class Seeded:
    written: int = 0
    #: Asked already: the target has a live question of this kind.
    already: int = 0


async def seed(db: AsyncSession, questions: Sequence[Question], by: Profile) -> Seeded:
    """Write the questions, each audited to the admin who ran it, and commit. A question whose
    target already has one is left alone, so a second run writes nothing. Sends no push."""
    result = Seeded()
    for question in questions:
        review_id = uuid.uuid4()
        inserted = await db.scalar(
            insert(AssignedReview)
            .values(
                id=review_id,
                kind=question.kind,
                target_id=question.target_id,
                assigned_to=question.assigned_to,
                snapshot=question.snapshot,
                wording=question.wording,
            )
            .on_conflict_do_nothing()
            .returning(AssignedReview.id)
        )
        if inserted is None:
            result.already += 1
            continue
        db.add(
            AdminAction(
                user_id=by.id,
                action_type="create",
                target_table="assigned_reviews",
                target_id=str(review_id),
                changes={
                    "assignedTo": str(question.assigned_to),
                    "kind": question.kind,
                    "targetId": str(question.target_id),
                    "snapshot": question.snapshot,
                    "wording": question.wording,
                    "seededBy": "seed_diary_questions",
                },
            )
        )
        result.written += 1
    await db.commit()
    return result
