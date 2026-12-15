"""A person's Letterboxd export, brought in from the app — AJ4 (#411–#413, #417).

Letterboxd's feed holds a person's last 50 diary entries, so the weekly sync never reaches the
rest of a new person's history. Settings → Watch history, and the setup wizard's Letterboxd
step, take the export instead, show what it would do, and write it at the person's tap, by the
plan and apply ``import_watch_history`` runs:

1. **Read**, in the request: :func:`~src.services.letterboxd.diary.read_diary` takes the ZIP or
   its ``diary.csv``. A file that is not a diary is refused before anything starts.
2. **Plan**, in the background, because a long diary takes minutes (Craig's 515 films took
   3,160 TMDB calls): :func:`plan_backfill` decides each line not yet recorded; AI5's rules
   (``diary_rules``) settle what they can of the doubtful ones; the rest become that person's
   diary questions (AI3), each offering the films it could be.
3. **Import**, at the person's tap: :func:`apply_backfill` writes the plain lines exactly as the
   script does, and :func:`diary_questions.seed` asks the rest. A viewing already recorded, by
   an earlier upload or by the weekly sync, is skipped by both: the export's links carry the
   viewing id the feed's guid does (``diary.py``).

**Nothing of the export is kept (#161).** It lives in this process's memory from the upload to
the import, an hour at most, and is dropped once the import is written. No table, file or log
line holds a title: a failure is logged by its type alone, because an exception's message or a
frame's variables could carry one. One API process serves the app (one uvicorn worker, one
Railway replica); a restart loses an import in progress, and the person uploads again, which
writes nothing twice.

**Their own diary only.** Each person has at most one import, found by who is asking.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.database import AsyncSessionLocal
from src.models.assigned_review import AssignedReview
from src.models.collection_item import owned_film
from src.models.movie import Movie
from src.models.profile import Profile
from src.services import diary_questions as diary
from src.services import diary_rules as rules
from src.services.audit import record_action
from src.services.film_rows import held_row
from src.services.identify.matcher import Identifier
from src.services.letterboxd.backfill import BackfillPlan, Planned, apply_backfill, plan_backfill
from src.services.letterboxd.diary import DiaryEntry
from src.tmdb import TMDBClient

log = structlog.get_logger(__name__)

PLANNING = "planning"
READY = "ready"
IMPORTING = "importing"
DONE = "done"
FAILED = "failed"
#: How long a plan waits for its tap, or a result for a look, before it is forgotten.
KEPT_FOR = timedelta(hours=1)

PLAN_FAILED = (
    "Your diary couldn't be matched to films just now. Nothing was written; try again later."
)
IMPORT_FAILED = (
    "The import stopped part-way. Upload the file again to finish: nothing already logged is "
    "logged twice."
)


class Busy(Exception):
    """This person's import is being planned or written."""


class NotReady(Exception):
    """No plan is waiting for this person's tap."""


@dataclass
class Job:
    """One person's import. Counts are all it shows; the lines go once it is written."""

    user_id: uuid.UUID
    name: str
    lines: int
    state: str = PLANNING
    #: Distinct films put to TMDB so far, for the progress line.
    films: int = 0
    #: Lines already in the app: watched by their viewing id, or asked about already.
    already: int = 0
    to_log: int = 0
    to_ask: int = 0
    #: Doubtful lines with no film to offer: neither written nor asked.
    not_found: int = 0
    logged: int = 0
    asked: int = 0
    problem: str | None = None
    touched: datetime = field(default_factory=utcnow)
    entries: list[DiaryEntry] = field(default_factory=list, repr=False)
    writes: BackfillPlan | None = field(default=None, repr=False)
    questions: list[diary.Question] = field(default_factory=list, repr=False)
    task: asyncio.Task[None] | None = field(default=None, repr=False)

    def forget(self) -> None:
        """Drop every line of the diary: what is left is counts."""
        self.entries = []
        self.writes = None
        self.questions = []


_jobs: dict[uuid.UUID, Job] = {}

#: Where the background steps open their session and TMDB client. Tests point these at their
#: own connection and the fake TMDB.
sessions: Callable[[], AbstractAsyncContextManager[AsyncSession]] = AsyncSessionLocal
films: Callable[[], AbstractAsyncContextManager[TMDBClient]] = TMDBClient


def _sweep() -> None:
    edge = utcnow() - KEPT_FOR
    for user_id, job in list(_jobs.items()):
        if job.state not in (PLANNING, IMPORTING) and job.touched < edge:
            job.forget()
            del _jobs[user_id]


def current(user_id: uuid.UUID) -> Job | None:
    """This person's import, if they have one."""
    _sweep()
    return _jobs.get(user_id)


def start(person: Profile, entries: list[DiaryEntry]) -> Job:
    """Plan ``entries`` for ``person`` in the background. Writes nothing."""
    waiting = current(person.id)
    if waiting is not None and waiting.state in (PLANNING, IMPORTING):
        raise Busy
    if waiting is not None:
        waiting.forget()
    job = Job(user_id=person.id, name=person.display_name, lines=len(entries), entries=entries)
    _jobs[person.id] = job
    job.task = asyncio.create_task(_plan(job))
    return job


def confirm(user_id: uuid.UUID) -> Job:
    """Write the plan waiting for this person's tap, in the background."""
    job = current(user_id)
    if job is None or job.state != READY:
        raise NotReady
    job.state = IMPORTING
    job.touched = utcnow()
    job.task = asyncio.create_task(_import(job))
    return job


def discard(user_id: uuid.UUID) -> None:
    """Forget this person's import. A plan being made stops; an import being written is not
    stopped part-way."""
    job = current(user_id)
    if job is None:
        return
    if job.state == IMPORTING:
        raise Busy
    if job.task is not None and not job.task.done():
        job.task.cancel()
    job.forget()
    del _jobs[user_id]


async def finished(user_id: uuid.UUID) -> None:
    """Wait for this person's background step, if one is running. For tests."""
    job = _jobs.get(user_id)
    if job is not None and job.task is not None:
        await job.task


def _fail(job: Job, exc: BaseException, problem: str) -> None:
    # The type alone: a message or a traceback could carry a title (#161).
    log.warning("diary_import_failed", step=job.state, error=type(exc).__name__)
    job.forget()
    job.state = FAILED
    job.problem = problem
    job.touched = utcnow()


def _progress(job: Job, count: int) -> None:
    job.films = count


async def _plan(job: Job) -> None:
    try:
        async with sessions() as db, films() as tmdb:
            plan = await plan_backfill(
                db,
                (job.user_id, job.name),
                job.entries,
                Identifier(tmdb),
                on_film=lambda count: _progress(job, count),
            )
            await _settle(db, tmdb, job, plan)
    except asyncio.CancelledError:
        raise
    except Exception as exc:  # noqa: BLE001 - kept on the job for the person; nobody waits
        _fail(job, exc, PLAN_FAILED)
        return
    job.already += job.lines - len(plan.entries)
    job.entries = []
    job.state = READY
    job.touched = utcnow()
    log.info(
        "diary_import_planned",
        lines=job.lines,
        already=job.already,
        to_log=job.to_log,
        to_ask=job.to_ask,
        not_found=job.not_found,
    )


async def _settle(db: AsyncSession, tmdb: TMDBClient, job: Job, plan: BackfillPlan) -> None:
    """AI5's rules on the doubtful lines: one they settle is written as a plain line; the rest
    become the person's questions, or are left out when nothing could be offered."""
    movies = list(await db.scalars(select(Movie).where(Movie.deleted_at.is_(None))))
    owned = set(await db.scalars(select(Movie.id).where(Movie.deleted_at.is_(None), owned_film())))
    by_tmdb = {movie.tmdb_id: movie for movie in movies if movie.tmdb_id is not None}
    asked = set(
        await db.scalars(
            select(AssignedReview.target_id).where(
                AssignedReview.kind == diary.ENTRY, AssignedReview.assigned_to == job.user_id
            )
        )
    )
    # Hand the connection back before the searches, as plan_backfill does.
    await db.commit()
    writes: list[Planned] = []
    for entry in plan.entries:
        if entry.action != "doubtful":
            writes.append(entry)
            continue
        if diary.entry_target(job.user_id, entry.viewing_id) in asked:
            # Asked by an earlier upload, or by AI3: the person's to answer, not ours to redo.
            job.already += 1
            continue
        decision = await rules.decide(tmdb, entry.title, entry.year, [])
        pick = decision.pick
        if pick is not None and pick.tmdb_id is not None and not _unidentified(pick, movies):
            listed = by_tmdb.get(pick.tmdb_id)
            if listed is None:
                entry.action = "new"
            else:
                entry.action = "owned" if listed.id in owned else "existing"
                entry.movie_id = str(listed.id)
            entry.tmdb_id = pick.tmdb_id
            entry.film = f"{pick.title} ({pick.year})" if pick.year else pick.title
            entry.reason = f"{decision.rule}: {decision.why}"
            writes.append(entry)
            continue
        offer = await _offer(db, tmdb, entry, pick, movies)
        await db.commit()
        if not offer:
            job.not_found += 1
            continue
        job.questions.append(diary.entry_question(job.user_id, _line(entry), offer))
    job.writes = BackfillPlan(
        person=plan.person, user_id=plan.user_id, entries=writes, tmdb_calls=plan.tmdb_calls
    )
    job.to_log = len(writes)
    job.to_ask = len(job.questions)


def _unidentified(pick: rules.Pick, movies: list[Movie]) -> bool:
    """Whether the catalogue holds a film of the pick's title and year with no TMDB id. A
    rule's pick is then asked, not written: writing it would add the film a second time."""
    if any(movie.tmdb_id == pick.tmdb_id for movie in movies):
        return False
    wanted = rules.words_of(pick.title)
    return any(
        movie.tmdb_id is None and movie.year == pick.year and rules.words_of(movie.title) == wanted
        for movie in movies
    )


def _line(entry: Planned) -> diary.DiaryLine:
    return diary.DiaryLine(
        viewing_id=entry.viewing_id,
        watched=date.fromisoformat(entry.watched_at),
        title=entry.title,
        year=entry.year,
        rating=Decimal(entry.rating) if entry.rating is not None else None,
        rewatch=entry.is_rewatch,
    )


async def _offer(
    db: AsyncSession,
    tmdb: TMDBClient,
    entry: Planned,
    pick: rules.Pick | None,
    movies: list[Movie],
) -> list[diary.Film]:
    """What a question about ``entry`` offers, three at most: a series the rules found, the
    catalogue's films of that title, then TMDB's, those of the line's year first."""
    wanted = rules.words_of(entry.title)
    offer: list[diary.Film] = []
    if pick is not None and pick.tmdb_tv_id is not None:
        held = await held_row(db, tmdb_tv_id=pick.tmdb_tv_id)
        live = held if held is not None and held.deleted_at is None else None
        offer.append(
            diary.Film(
                pick.title, pick.year, None, live.id if live else None, None, pick.tmdb_tv_id
            )
        )
    named = [movie for movie in movies if rules.words_of(movie.title) == wanted]
    named.sort(key=lambda movie: movie.year != entry.year)
    for movie in named:
        director = await diary.director_of(db, movie.id)
        offer.append(diary.Film(movie.title, movie.year, director, movie.id, movie.tmdb_id))
    seen = {film.tmdb_id for film in offer if film.tmdb_id is not None}
    hits = (await tmdb.search_movie(entry.title, year=entry.year)).results if entry.year else []
    hits += (await tmdb.search_movie(entry.title)).results
    same = [hit for hit in hits if rules.words_of(hit.title) == wanted]
    same.sort(key=lambda hit: hit.year != entry.year)
    for hit in same:
        if len(offer) >= len(diary.FILM_CHOICES):
            break
        if hit.id in seen:
            continue
        seen.add(hit.id)
        offer.append(await diary.offered(db, tmdb, hit.id))
    if not offer and entry.year is not None:
        offer = await diary.series_offered(db, tmdb, entry.title, entry.year)
    return offer[: len(diary.FILM_CHOICES)]


async def _import(job: Job) -> None:
    try:
        async with sessions() as db, films() as tmdb:
            if job.writes is None:
                raise NotReady
            written = await apply_backfill(db, job.writes, tmdb)
            person = await db.get(Profile, job.user_id)
            asked = diary.Seeded()
            if person is not None and job.questions:
                asked = await diary.seed(db, job.questions, by=person)
            record_action(
                db,
                user_id=job.user_id,
                action_type="create",
                target_table="watch_log",
                target_id=job.user_id,
                changes={
                    "letterboxdExport": {
                        "lines": job.lines,
                        "logged": written.written,
                        "filmsAdded": written.films_added,
                        "asked": asked.written,
                    }
                },
            )
            await db.commit()
    except asyncio.CancelledError:
        raise
    except Exception as exc:  # noqa: BLE001 - kept on the job for the person; nobody waits
        _fail(job, exc, IMPORT_FAILED)
        return
    job.logged = written.written
    job.asked = asked.written
    job.forget()
    job.state = DONE
    job.touched = utcnow()
    log.info(
        "diary_import_written",
        logged=written.written,
        films_added=written.films_added,
        already=written.already,
        asked=asked.written,
    )
