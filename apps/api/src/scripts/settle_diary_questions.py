"""Settle the plain diary questions by rule, at the owner's word — AI5 (#407).

Two steps, as the seeding has (``seed_diary_questions``):

    DATABASE_URL=<the read-only role> TMDB_READ_TOKEN=... PYTHONPATH=apps/api \\
      apps/api/.venv/bin/python3.12 -m src.scripts.settle_diary_questions plan \\
        --out .letterboxd-export/recovery-2026-11-12/settle-plan.json

    DATABASE_URL=<live> TMDB_READ_TOKEN=... PYTHONPATH=apps/api \\
      apps/api/.venv/bin/python3.12 -m src.scripts.settle_diary_questions apply \\
        --plan .letterboxd-export/recovery-2026-11-12/settle-plan.json --hash <the plan's hash>

``plan`` writes nothing. For each diary question still open it asks the rules
(:mod:`src.services.diary_rules`) which film or series the line is. It saves the questions it
would settle, those it would ask again with a series offered first, and those it leaves as
they are, and prints the counts per person and rule and the plan's hash.

``apply`` is a live data change, at the owner's word, after a backup run. It writes only the
plan whose hash is given, and only at the counts the owner approved on 12 Dec ("Go for 1–3"):
**settled, Craig 69 and Mark 10; asked again, Craig 3.** Every question must still be open,
unanswered and as the plan read it, or nothing is written. A settled question is answered as its
person's tap answers it, by the same code: the watch recorded with its viewing id, date, rating
and rewatch flag, or the corrected watch moved. A film the question did not offer is offered
first, then answered. Each is audited to the owner, with its rule and his word. **This is the
one exception to AI3's rule that only a diary's person answers its questions (#406), taken at
the owner's word for Mark's ten too (#407).** It sends no push.

The plan names films a person watched: it stays in the private export on the Mac (#161).
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import uuid
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.clock import utcnow
from src.config import settings
from src.models.assigned_review import AssignedReview
from src.models.profile import Profile
from src.scripts import seed_diary_questions as seeding
from src.services import assigned_reviews as reviews
from src.services import diary_questions as diary
from src.services import diary_rules as rules
from src.services.film_rows import held_row
from src.tmdb import TMDBClient

PLAN_VERSION = 1
#: What the owner approved on 12 Dec (#407): the questions settled by rule, and those asked
#: again with the series first, each person's own.
SETTLE = {"Craig": 69, "Mark": 10}
REASK = {"Craig": 3, "Mark": 0}
WORD = 'the owner, 12 Dec 2026 ("Go for 1–3", #407)'


class Source(rules.Lookup, seeding.FilmSource, Protocol):
    """TMDB as planning reads it: the rules' lookups and a film's director."""


def plan_hash(saved: dict[str, Any]) -> str:
    body = {"settle": saved["settle"], "reask": saved["reask"]}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def _logged(row: AssignedReview) -> str:
    year = row.snapshot.get("year")
    return f"{row.snapshot['title']} ({year})" if year else str(row.snapshot["title"])


async def _choice(db: AsyncSession, tmdb: Source, pick: rules.Pick) -> dict[str, Any]:
    """A pick as a card offers it: the catalogue's row when it has it, with a film's director."""
    if pick.tmdb_tv_id is not None:
        held = await held_row(db, tmdb_tv_id=pick.tmdb_tv_id)
        live = held if held is not None and held.deleted_at is None else None
        film = diary.Film(
            pick.title, pick.year, None, live.id if live else None, None, pick.tmdb_tv_id
        )
        return diary.choice_fields(film)
    assert pick.tmdb_id is not None
    return diary.choice_fields(await seeding.offered(db, tmdb, pick.tmdb_id))


def _answer_of(choices: list[dict[str, Any]], pick: rules.Pick) -> str | None:
    """The value of the choice that offers ``pick``, if the card offers it."""
    for choice in choices:
        if choice["value"] == diary.NONE:
            continue
        if pick.is_series and choice.get("tmdbTvId") == pick.tmdb_tv_id:
            return str(choice["value"])
        if (
            not pick.is_series
            and choice.get("tmdbTvId") is None
            and choice.get("tmdbId") == pick.tmdb_id
        ):
            return str(choice["value"])
    return None


@dataclass
class Plan:
    settle: list[dict[str, Any]] = field(default_factory=list)
    reask: list[dict[str, Any]] = field(default_factory=list)
    left: list[dict[str, Any]] = field(default_factory=list)

    def saved(self) -> dict[str, Any]:
        return {
            "version": PLAN_VERSION,
            "settle": self.settle,
            "reask": self.reask,
            "left": self.left,
        }


async def open_questions(db: AsyncSession, people: dict[str, uuid.UUID]) -> list[AssignedReview]:
    """The people's diary questions still waiting: unanswered, not closed, not deleted."""
    found = await db.scalars(
        select(AssignedReview)
        .where(
            AssignedReview.kind.in_(diary.DIARY_KINDS),
            AssignedReview.assigned_to.in_(list(people.values())),
            AssignedReview.answer.is_(None),
            AssignedReview.closed_at_utc.is_(None),
            AssignedReview.deleted_at.is_(None),
        )
        .order_by(AssignedReview.created_at, AssignedReview.id)
    )
    return list(found)


async def plan_settling(db: AsyncSession, tmdb: Source, people: dict[str, uuid.UUID]) -> Plan:
    """What the rules would settle, ask again or leave, for every open diary question. Writes
    nothing."""
    names = {person_id: name for name, person_id in people.items()}
    plan = Plan()
    for row in await open_questions(db, people):
        choices: list[dict[str, Any]] = (row.wording or {})["choices"]
        offered = [choice for choice in choices if choice["value"] != diary.NONE]
        title, year = row.snapshot["title"], row.snapshot.get("year")
        decision = await rules.decide(tmdb, title, year, offered)
        common = {
            "questionId": str(row.id),
            "revision": row.revision,
            "person": names[row.assigned_to],
            "kind": row.kind,
            "logged": _logged(row),
        }
        if decision.pick is not None:
            answer = _answer_of(choices, decision.pick)
            reworded = None
            if answer is None:
                reworded = diary.offering_first(choices, await _choice(db, tmdb, decision.pick))
                answer = diary.FILM_CHOICES[0]
            plan.settle.append(
                {
                    **common,
                    "rule": decision.rule,
                    "why": decision.why,
                    "answer": answer,
                    "label": next(
                        c["label"] for c in (reworded or choices) if c["value"] == answer
                    ),
                    "choices": reworded,
                }
            )
            continue
        series = await rules.series_first(tmdb, title)
        if series is not None and _answer_of(choices, series) is None:
            first = await _choice(db, tmdb, series)
            plan.reask.append({**common, "choices": diary.offering_first(choices, first)})
            continue
        plan.left.append({**common, "why": decision.why})
    return plan


@dataclass
class Settled:
    settled: int = 0
    reasked: int = 0


def _counts(items: list[dict[str, Any]], approved: dict[str, int]) -> dict[str, int]:
    found = Counter(item["person"] for item in items)
    return {person: found.get(person, 0) for person in sorted(set(approved) | set(found))}


async def _locked(
    db: AsyncSession, item: dict[str, Any], people: dict[str, uuid.UUID]
) -> AssignedReview:
    """The planned question, locked, if it is still open and as the plan read it."""
    row = await db.scalar(
        select(AssignedReview)
        .where(AssignedReview.id == uuid.UUID(item["questionId"]))
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    stale = SystemExit(f"{item['logged']} is not as the plan read it. Nothing was written.")
    if (
        row is None
        or row.kind not in diary.DIARY_KINDS
        or row.deleted_at is not None
        or row.closed_at_utc is not None
        or row.answer is not None
        or row.revision != item["revision"]
        or row.assigned_to != people.get(item["person"])
    ):
        raise stale
    current, resolved = await reviews.row_context(db, row, lock=True)
    if resolved or current != row.snapshot:
        raise stale
    return row


async def apply_plan(
    db: AsyncSession,
    saved: dict[str, Any],
    expected: str,
    people: dict[str, uuid.UUID],
    by: Profile,
    tmdb: diary.Details | None,
    approved: tuple[dict[str, int], dict[str, int]] = (SETTLE, REASK),
) -> Settled:
    """Write the plan if its hash is ``expected``, its counts are the ``approved`` ones and every
    question is still as it read them; otherwise stop, having written nothing."""
    if plan_hash(saved) != expected:
        raise SystemExit("The plan is not the one whose hash was given. Nothing was written.")
    settle_ok, reask_ok = approved
    counts = (_counts(saved["settle"], settle_ok), _counts(saved["reask"], reask_ok))
    wanted = (
        {person: settle_ok.get(person, 0) for person in counts[0]},
        {person: reask_ok.get(person, 0) for person in counts[1]},
    )
    if counts != wanted:
        raise SystemExit(
            f"The plan settles {counts[0]} and asks again {counts[1]}, not the approved "
            f"{settle_ok} and {reask_ok}. Nothing was written."
        )
    rows = {
        item["questionId"]: await _locked(db, item, people)
        for item in [*saved["settle"], *saved["reask"]]
    }
    result = Settled()
    try:
        for item in saved["settle"]:
            row = rows[item["questionId"]]
            changes: dict[str, Any] = {}
            if item["choices"] is not None:
                before = (row.wording or {})["choices"]
                row.wording = {**(row.wording or {}), "choices": item["choices"]}
                changes["choices"] = {"from": before, "to": item["choices"]}
            written = await diary.record(db, row, item["answer"], tmdb)
            row.answer = item["answer"]
            row.answered_at_utc = utcnow()
            row.revision += 1
            reviews.audit(
                db,
                row,
                by,
                {
                    "answer": {"from": None, "to": row.answer},
                    "revision": row.revision,
                    "settledBy": "rule",
                    "rule": item["rule"],
                    "why": item["why"],
                    "atWordOf": WORD,
                    **changes,
                    **written,
                },
            )
            result.settled += 1
        for item in saved["reask"]:
            row = rows[item["questionId"]]
            before = (row.wording or {})["choices"]
            row.wording = {**(row.wording or {}), "choices": item["choices"]}
            row.revision += 1
            reviews.audit(
                db,
                row,
                by,
                {
                    "choices": {"from": before, "to": item["choices"]},
                    "revision": row.revision,
                    "askedAgainBy": "rule",
                    "atWordOf": WORD,
                },
            )
            result.reasked += 1
    except HTTPException as refused:
        await db.rollback()
        raise SystemExit(f"{refused.detail} Nothing was written.") from refused
    await db.commit()
    return result


async def _people(db: AsyncSession) -> dict[str, uuid.UUID]:
    return {name: await seeding._person(db, name) for name in SETTLE}


async def run_plan(out: Path) -> int:
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    try:
        async with (
            async_sessionmaker(engine, expire_on_commit=False)() as db,
            TMDBClient() as tmdb,
        ):
            plan = await plan_settling(db, tmdb, await _people(db))
            await db.rollback()
    finally:
        await engine.dispose()
    saved = plan.saved()
    out.write_text(json.dumps(saved, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for (person, rule), count in sorted(
        Counter((i["person"], i["rule"]) for i in plan.settle).items()
    ):
        print(f"  {person:<6} {rule:<13} {count}")
    print(f"Settled {_counts(plan.settle, SETTLE)}; approved {SETTLE}")
    print(f"Asked again {_counts(plan.reask, REASK)}; approved {REASK}")
    print(f"Left as they are {_counts(plan.left, SETTLE)}")
    print(f"Plan saved to {out}\nHash {plan_hash(saved)}")
    print("Nothing was written. `apply --plan … --hash …` writes it, at the owner's word.")
    return 0


async def run_apply(plan_path: Path, expected: str) -> int:
    saved = json.loads(plan_path.read_text(encoding="utf-8"))
    if saved.get("version") != PLAN_VERSION:
        raise SystemExit(f"Plan version {saved.get('version')}, expected {PLAN_VERSION}")
    if not settings.tmdb_read_token:
        raise SystemExit("TMDB_READ_TOKEN is needed to add the films the catalogue lacks.")
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    try:
        async with (
            async_sessionmaker(engine, expire_on_commit=False)() as db,
            TMDBClient() as tmdb,
        ):
            people = await _people(db)
            admin = await db.get(Profile, people["Craig"])
            assert admin is not None
            result = await apply_plan(db, saved, expected, people, admin, tmdb)
    finally:
        await engine.dispose()
    print(f"Settled {result.settled}; asked again {result.reasked}. No push was sent.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="decide every open question; write nothing")
    plan.add_argument("--out", required=True, type=Path, help="Where the plan is saved")
    apply = commands.add_parser("apply", help="write a saved plan, at the owner's word")
    apply.add_argument("--plan", required=True, type=Path)
    apply.add_argument("--hash", required=True, help="The hash `plan` printed")
    args = parser.parse_args()
    if args.command == "plan":
        return asyncio.run(run_plan(args.out))
    return asyncio.run(run_apply(args.plan, args.hash))


if __name__ == "__main__":
    raise SystemExit(main())
