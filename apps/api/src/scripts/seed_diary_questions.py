"""Ask the doubtful Letterboxd diary of its own people, one question each — AI3 (#406).

Two steps, as the diary backfill has (``import_watch_history``):

    DATABASE_URL=<the read-only role> TMDB_READ_TOKEN=... PYTHONPATH=apps/api \\
      apps/api/.venv/bin/python3.12 -m src.scripts.seed_diary_questions plan \\
        --export .letterboxd-export --out .letterboxd-export/recovery-2026-11-12/questions.json

    DATABASE_URL=<live> PYTHONPATH=apps/api \\
      apps/api/.venv/bin/python3.12 -m src.scripts.seed_diary_questions apply \\
        --plan .letterboxd-export/recovery-2026-11-12/questions.json --hash <the plan's hash>

``plan`` writes nothing to the database. It reads the private export on the Mac: the review of
12 Nov (``recovery-2026-11-12/doubtful-review.csv``), each person's amended backfill plan for the
viewing ids, ratings and rewatch flags, and the doubtful corrections (``repoint.json``). For each
entry no watch records yet it offers the films the review found (up to three, each with its
director); for each correction whose watch still sits where it did, the films TMDB holds of the
logged title and year. It saves the questions and prints the counts per person and the plan's
hash.

``apply`` is a live data change, at the owner's word, after a backup run. It writes the plan's
questions only when the plan's hash is the one given and, checked again against live rows, **the
counts are the approved ones: Craig 72, Mark 10. Any other count stops it before it writes.**
Each person is asked only their own diary. A question already asked is left alone, so a second
apply writes nothing. It sends no push: the questions wait in Needs you.

The export is personal and never enters git (#161); nor does the plan.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import hashlib
import json
import re
import uuid
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.config import settings
from src.models.movie import Movie, MovieCredit
from src.models.profile import Profile
from src.models.watch_log import WatchLog
from src.services import diary_questions as diary
from src.services.film_rows import held_row
from src.tmdb import TMDBClient
from src.tmdb.models import Movie as TmdbMovie
from src.tmdb.models import SearchResults, TvSearchResults

PLAN_VERSION = 1
#: The counts the owner approved on 11 Dec (#406, decision 3): each person's own.
APPROVED = {"Craig": 72, "Mark": 10}
REVIEW = Path("recovery-2026-11-12/doubtful-review.csv")
BACKFILL = "recovery-2026-11-12/{person}-backfill-amended.json"
REPOINT = Path("repoint.json")
#: The review's tiers still to ask; tier 1 was written on 12 Nov.
ASKED_TIERS = ("2 likely", "3 choice")
_LIKELY = re.compile(r"(?P<title>.+?) \((?P<year>\d{4})\) \[tmdb (?P<tmdb>\d+)\]")


class FilmSource(Protocol):
    """What planning asks of TMDB. :class:`~src.tmdb.TMDBClient` is one."""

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


@dataclass(frozen=True)
class Candidate:
    title: str
    year: int
    tmdb_id: int


def likely_films(text: str) -> list[Candidate]:
    """The films the review offered, in its order: ``Hitch (2005) [tmdb 8488]; …``."""
    return [
        Candidate(m["title"].strip(), int(m["year"]), int(m["tmdb"]))
        for m in (_LIKELY.match(part.strip()) for part in text.split(";"))
        if m is not None
    ]


def _year(release_date: str | None) -> int | None:
    return int(release_date[:4]) if release_date and release_date[:4].isdigit() else None


async def _director(db: AsyncSession, movie_id: uuid.UUID) -> str | None:
    name: str | None = await db.scalar(
        select(MovieCredit.person_name)
        .where(MovieCredit.movie_id == movie_id, MovieCredit.role == "director")
        .order_by(MovieCredit.person_name)
        .limit(1)
    )
    return name


async def series_offered(
    db: AsyncSession, tmdb: FilmSource, title: str, year: int
) -> list[diary.Film]:
    """The TV series TMDB holds of a diary line's title and year: what the review found for a
    line Letterboxd logged that TMDB lists only as a series (7 of Craig's, 11 Dec)."""
    found = await tmdb.search_tv(title)
    films = []
    for hit in found.results:
        if _year(hit.first_air_date) != year:
            continue
        held = await held_row(db, tmdb_tv_id=hit.id)
        live = held if held is not None and held.deleted_at is None else None
        films.append(
            diary.Film(hit.name, year, None, live.id if live else None, None, tmdb_tv_id=hit.id)
        )
    return films[: len(diary.FILM_CHOICES)]


async def offered(db: AsyncSession, tmdb: FilmSource, tmdb_id: int) -> diary.Film:
    """A film as a card offers it: the catalogue's row when it has the film, else TMDB's."""
    movie: Movie | None = await db.scalar(
        select(Movie).where(Movie.tmdb_id == tmdb_id, Movie.deleted_at.is_(None))
    )
    if movie is not None:
        return diary.Film(
            movie.title, movie.year, await _director(db, movie.id), movie.id, movie.tmdb_id
        )
    details = await tmdb.get_movie_full(tmdb_id)
    crew = details.credits.crew if details.credits else []
    director = next((member.name for member in crew if member.job == "Director"), None)
    return diary.Film(details.title, _year(details.release_date), director, None, tmdb_id)


@dataclass
class Plan:
    questions: list[tuple[str, diary.Question]] = field(default_factory=list)
    #: Why an entry or correction is not asked, in words for the owner.
    left: list[str] = field(default_factory=list)

    def counts(self) -> dict[str, int]:
        found = Counter(person for person, _question in self.questions)
        return {person: found.get(person, 0) for person in APPROVED}

    def rows(self) -> list[dict[str, Any]]:
        return [
            {
                "person": person,
                "kind": question.kind,
                "assignedTo": str(question.assigned_to),
                "targetId": str(question.target_id),
                "snapshot": question.snapshot,
                "wording": question.wording,
            }
            for person, question in self.questions
        ]

    def digest(self) -> str:
        return plan_hash(self.rows())


def plan_hash(rows: list[dict[str, Any]]) -> str:
    return hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()


def _rating(value: Any) -> Decimal | None:
    return Decimal(str(value)) if value not in (None, "") else None


async def _person(db: AsyncSession, name: str) -> uuid.UUID:
    """The profile's id by its name, and nothing else: the read-only role reads only these."""
    person_id: uuid.UUID | None = await db.scalar(
        select(Profile.id).where(Profile.display_name == name)
    )
    if person_id is None:
        raise SystemExit(f"No profile named {name!r}")
    return person_id


async def _recorded(db: AsyncSession, user_id: uuid.UUID, viewing_id: str) -> bool:
    found = await db.scalar(
        select(WatchLog.id).where(
            WatchLog.user_id == user_id, WatchLog.letterboxd_viewing_id == viewing_id
        )
    )
    return found is not None


async def people_named(db: AsyncSession) -> dict[str, uuid.UUID]:
    """Craig's and Mark's profile ids, by name."""
    return {name: await _person(db, name) for name in APPROVED}


async def plan_questions(
    db: AsyncSession, tmdb: FilmSource, export: Path, people: dict[str, uuid.UUID]
) -> Plan:
    """Every question still to ask, from the export and live rows. Writes nothing."""
    plan = Plan()
    lines: dict[tuple[str, str, str, str], list[dict[str, Any]]] = {}
    for name in people:
        backfill = json.loads(
            (export / BACKFILL.format(person=name.lower())).read_text(encoding="utf-8")
        )
        for entry in backfill["entries"]:
            if entry["action"] == "doubtful":
                key = (name, entry["watched_at"], entry["title"], str(entry["year"] or ""))
                lines.setdefault(key, []).append(entry)
    with (export / REVIEW).open(encoding="utf-8", newline="") as review:
        rows = [row for row in csv.DictReader(review) if row["tier"] in ASKED_TIERS]
    for row in rows:
        name = row["person"]
        label = f"{name}: {row['title']} ({row['year']}) on {row['watched']}"
        found = lines.get((name, row["watched"], row["title"], row["year"]), [])
        if len(found) != 1:
            plan.left.append(f"{label}: {len(found)} diary lines match it")
            continue
        entry = found[0]
        user_id = people[name]
        if await _recorded(db, user_id, entry["viewing_id"]):
            plan.left.append(f"{label}: recorded since")
            continue
        candidates = likely_films(row["likely film"])[: len(diary.FILM_CHOICES)]
        films = [await offered(db, tmdb, candidate.tmdb_id) for candidate in candidates]
        if not films and "as a TV series" in row["why doubtful on 14 Oct"]:
            films = await series_offered(db, tmdb, row["title"], int(row["year"]))
        if not films:
            plan.left.append(f"{label}: the review offered no film")
            continue
        line = diary.DiaryLine(
            viewing_id=entry["viewing_id"],
            watched=date.fromisoformat(entry["watched_at"]),
            title=entry["title"],
            year=entry["year"],
            rating=_rating(entry["rating"]),
            rewatch=bool(entry["is_rewatch"]),
        )
        plan.questions.append((name, diary.entry_question(user_id, line, films)))
    moves = json.loads((export / REPOINT).read_text(encoding="utf-8"))["moves"]
    for move in moves:
        if move["action"] != "doubtful":
            continue
        await _correction(db, tmdb, plan, people, move)
    return plan


async def _correction(
    db: AsyncSession,
    tmdb: FilmSource,
    plan: Plan,
    people: dict[str, uuid.UUID],
    move: dict[str, Any],
) -> None:
    watch = await db.get(WatchLog, uuid.UUID(move["watch_id"]))
    label = f"{move['logged']} on {move['watched_at']}"
    if watch is None or watch.deleted_at is not None:
        plan.left.append(f"{label}: the watch is gone")
        return
    if str(watch.movie_id) != move["from_movie_id"]:
        plan.left.append(f"{label}: moved since")
        return
    current = await db.get(Movie, watch.movie_id)
    assert current is not None
    if f"{current.title} ({current.year})" == move["logged"]:
        # Its film was identified again as the one logged (the 11 Dec read-back): nothing to ask.
        plan.left.append(f"{label}: already on the film it was logged as")
        return
    name = next((person for person, pid in people.items() if pid == watch.user_id), None)
    if name is None:
        plan.left.append(f"{label}: not Craig's or Mark's")
        return
    title, _, year_text = move["logged"].rpartition(" (")
    year = int(year_text.rstrip(")"))
    found = await tmdb.search_movie(title, year=year)
    same_year = [hit for hit in found.results if _year(hit.release_date) == year]
    if not same_year:
        plan.left.append(f"{label}: TMDB has no {year} film of this title")
        return
    films = [await offered(db, tmdb, hit.id) for hit in same_year[: len(diary.FILM_CHOICES)]]
    on = diary.Film(
        current.title,
        current.year,
        await _director(db, current.id),
        current.id,
        current.tmdb_id,
    )
    line = diary.DiaryLine(
        viewing_id=watch.letterboxd_viewing_id or move["viewing_id"],
        watched=watch.watched_at,
        title=title,
        year=year,
        rating=None,
        rewatch=False,
    )
    plan.questions.append(
        (name, diary.correction_question(watch.user_id, watch.id, line, on, films))
    )


def _question(row: dict[str, Any]) -> diary.Question:
    return diary.Question(
        kind=row["kind"],
        assigned_to=uuid.UUID(row["assignedTo"]),
        target_id=uuid.UUID(row["targetId"]),
        snapshot=row["snapshot"],
        wording=row["wording"],
    )


async def still_to_ask(db: AsyncSession, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The plan's questions whose entry is still unrecorded, or whose watch still sits where
    the plan found it: what applying would ask, checked again against live rows."""
    keep = []
    for row in rows:
        snapshot = row["snapshot"]
        user_id = uuid.UUID(row["assignedTo"])
        if row["kind"] == diary.ENTRY:
            if not await _recorded(db, user_id, snapshot["viewingId"]):
                keep.append(row)
            continue
        watch = await db.get(WatchLog, uuid.UUID(row["targetId"]))
        if (
            watch is not None
            and watch.deleted_at is None
            and (str(watch.movie_id) == snapshot["movieId"])
        ):
            keep.append(row)
    return keep


async def apply_plan(
    db: AsyncSession,
    saved: dict[str, Any],
    expected: str,
    people: dict[str, uuid.UUID],
    by: Profile,
    approved: dict[str, int] = APPROVED,
) -> diary.Seeded:
    """Write the plan's questions if its hash is ``expected``, each is its own person's, and
    its live counts are the ``approved`` ones; otherwise stop, having written nothing."""
    rows: list[dict[str, Any]] = saved["questions"]
    if plan_hash(rows) != expected:
        raise SystemExit("The plan is not the one whose hash was given. Nothing was written.")
    for row in rows:
        if row["person"] not in people or str(people[row["person"]]) != row["assignedTo"]:
            raise SystemExit("A question is not its own person's. Nothing was written.")
    asking = await still_to_ask(db, rows)
    counts = Counter(row["person"] for row in asking)
    found = {person: counts.get(person, 0) for person in approved}
    if found != approved or len(asking) != sum(approved.values()):
        raise SystemExit(
            f"The questions to ask are {found}, not the approved {approved}. Nothing was written."
        )
    return await diary.seed(db, [_question(row) for row in asking], by)


async def run_plan(export: Path, out: Path) -> int:
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    try:
        async with (
            async_sessionmaker(engine, expire_on_commit=False)() as db,
            TMDBClient() as tmdb,
        ):
            plan = await plan_questions(db, tmdb, export, await people_named(db))
            await db.rollback()
    finally:
        await engine.dispose()
    saved = {"version": PLAN_VERSION, "questions": plan.rows(), "left": plan.left}
    out.write_text(json.dumps(saved, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    kinds = Counter((person, question.kind) for person, question in plan.questions)
    for (person, kind), count in sorted(kinds.items()):
        print(f"  {person:<6} {kind:<17} {count}")
    print(f"Counts {plan.counts()}; approved {APPROVED}")
    print(f"Not asked: {len(plan.left)}")
    print(f"Plan saved to {out}\nHash {plan.digest()}")
    print("Nothing was written. `apply --plan … --hash …` writes it, at the owner's word.")
    return 0


async def run_apply(plan_path: Path, expected: str) -> int:
    saved = json.loads(plan_path.read_text(encoding="utf-8"))
    if saved.get("version") != PLAN_VERSION:
        raise SystemExit(f"Plan version {saved.get('version')}, expected {PLAN_VERSION}")
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    try:
        async with async_sessionmaker(engine, expire_on_commit=False)() as db:
            people = await people_named(db)
            admin = await db.get(Profile, people["Craig"])
            assert admin is not None
            result = await apply_plan(db, saved, expected, people, admin)
    finally:
        await engine.dispose()
    print(f"Asked {result.written}; already asked {result.already}. No push was sent.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="decide every question; write nothing")
    plan.add_argument("--export", required=True, type=Path, help="The .letterboxd-export folder")
    plan.add_argument("--out", required=True, type=Path, help="Where the plan is saved")
    apply = commands.add_parser("apply", help="write a saved plan, at the owner's word")
    apply.add_argument("--plan", required=True, type=Path)
    apply.add_argument("--hash", required=True, help="The hash `plan` printed")
    args = parser.parse_args()
    if args.command == "plan":
        return asyncio.run(run_plan(args.export, args.out))
    return asyncio.run(run_apply(args.plan, args.hash))


if __name__ == "__main__":
    raise SystemExit(main())
