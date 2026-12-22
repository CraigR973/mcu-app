"""Settle the Disc specs queue by rule, at the owner's word — `DECISIONS.md` #437.

Two steps, as AI5's settling has (``settle_diary_questions``):

    DATABASE_URL=<the read-only role> PYTHONPATH=apps/api \\
      apps/api/.venv/bin/python3.12 -m src.scripts.settle_spec_queue plan --out plan.json

    DATABASE_URL=<live> PYTHONPATH=apps/api \\
      apps/api/.venv/bin/python3.12 -m src.scripts.settle_spec_queue apply \\
        --plan plan.json --hash <the plan's hash>

``plan`` writes nothing. For each disc still waiting for Craig, with nothing decided by a person,
it reads the disc's stored search results, each page's match as the search judged it, and
asks the rules
(:mod:`src.services.specs.queue_rules`) which page it is. It saves the discs they settle and
prints the counts per rule and the plan's hash.

``apply`` is a live data change, at the owner's word ("yes to both", 22 Dec). It writes only
the plan whose hash is given, and only at the counts he approved: **33 pages and 1 skip.**
Every disc must still be waiting, undecided and as the plan read it, or nothing is written. A
page is written as the matcher's own pick (``accepted``, ``how = auto``), so the nightly
batch fetches it within #110's bounds and checks its year; a skip is written as skipped, and
the skipped list can put it back (AI2). Each is audited to the owner, with its rule and his
word. No search is sent and nothing is fetched here.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import uuid
from collections import Counter
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.clock import utcnow
from src.config import settings
from src.models.collection_item import CollectionItem
from src.models.movie import Movie
from src.models.profile import Profile
from src.models.specs_backfill import SpecCandidate, SpecLookup
from src.services.audit import record_action
from src.services.found_for import stamp
from src.services.specs.backfill import DiscRow, _in_scope, catalogued_on, prune_candidates
from src.services.specs.bluray_com import is_release_url
from src.services.specs.candidates import judge
from src.services.specs.queue_rules import settle
from src.services.specs.search import SearchHit

PLAN_VERSION = 1
#: What the owner approved on 22 Dec (#437): pages chosen by rule, and discs skipped.
APPROVED = {"pages": 33, "skips": 1}
WORD = 'the owner, 22 Dec 2026 ("yes to both", #437)'


def plan_hash(saved: dict[str, Any]) -> str:
    body = sorted(f"{item['lookupId']} {item['url'] or 'skip'}" for item in saved["settle"])
    return hashlib.sha256("\n".join(body).encode()).hexdigest()


@dataclass
class Plan:
    settle: list[dict[str, Any]] = field(default_factory=list)
    waiting: int = 0

    def saved(self) -> dict[str, Any]:
        return {"version": PLAN_VERSION, "waiting": self.waiting, "settle": self.settle}


def counts(items: list[dict[str, Any]]) -> dict[str, int]:
    pages = sum(1 for item in items if item["url"] is not None)
    return {"pages": pages, "skips": len(items) - pages}


async def _waiting(db: AsyncSession) -> list[tuple[SpecLookup, CollectionItem, Movie, str]]:
    """Discs waiting for Craig that no person has decided, owned, of a live film, with no
    specs yet: the second look's own scope (`backfill.second_look`)."""
    fmt, conditions = _in_scope()
    rows = await db.execute(
        select(SpecLookup, CollectionItem, Movie, fmt)
        .join(CollectionItem, CollectionItem.id == SpecLookup.collection_item_id)
        .join(Movie, Movie.id == CollectionItem.movie_id)
        .where(
            SpecLookup.status == "needs_you",
            SpecLookup.decided_by.is_(None),
            CollectionItem.specs_source_url.is_(None),
            *conditions,
        )
        .order_by(Movie.title, CollectionItem.id)
    )
    return [(lookup, item, movie, code) for lookup, item, movie, code in rows.all()]


async def plan_settling(db: AsyncSession) -> Plan:
    """What the rules settle among the waiting discs. Writes nothing."""
    plan = Plan()
    for lookup, item, movie, code in await _waiting(db):
        plan.waiting += 1
        stored = list(
            await db.scalars(
                select(SpecCandidate)
                .where(SpecCandidate.lookup_id == lookup.id, SpecCandidate.origin == "search")
                .order_by(SpecCandidate.rank)
            )
        )
        row = DiscRow(
            item_id=item.id,
            movie_id=movie.id,
            title=movie.title,
            identified=movie.tmdb_id is not None,
            year=movie.year,
            format_code=code,
            grouping=item.sub_category,
            catalogued_on=catalogued_on(item.import_source_row, item.added_at_utc),
        )
        # Whether each page matches is as the search stored it: a disc searched harder was
        # judged under its UK title ("X-Men 2" for X2), which the film's own does not carry.
        stored_match = {c.url: c.matches for c in stored}
        judged = [
            replace(c, matches=stored_match.get(c.url, c.matches))
            for c in judge([SearchHit(c.url, c.title, c.snippet or "") for c in stored], row.disc)
        ]
        found = settle(judged, row.disc, note=lookup.note, typed_edition=item.edition)
        if found is None:
            continue
        page = next((c.title for c in judged if c.url == found.url), None)
        plan.settle.append(
            {
                "lookupId": str(lookup.id),
                "itemId": str(item.id),
                "note": lookup.note,
                "foundFor": lookup.found_for,
                "film": f"{movie.title} ({movie.year})" if movie.year else movie.title,
                "rule": found.rule,
                "url": found.url,
                "page": page,
                "why": found.why,
            }
        )
    return plan


@dataclass
class Settled:
    pages: int = 0
    skips: int = 0


async def _locked(db: AsyncSession, item: dict[str, Any]) -> tuple[SpecLookup, Movie]:
    """The planned disc, locked, if it still waits undecided, as the plan read it."""
    lookup = await db.scalar(
        select(SpecLookup)
        .where(SpecLookup.id == uuid.UUID(item["lookupId"]))
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    stale = SystemExit(f"{item['film']} is not as the plan read it. Nothing was written.")
    if (
        lookup is None
        or lookup.status != "needs_you"
        or lookup.decided_by is not None
        or str(lookup.collection_item_id) != item["itemId"]
        or lookup.note != item["note"]
        or lookup.found_for != item["foundFor"]
    ):
        raise stale
    copy = await db.get(CollectionItem, lookup.collection_item_id)
    movie = await db.get(Movie, copy.movie_id) if copy is not None else None
    if copy is None or movie is None or copy.deleted_at is not None or copy.specs_source_url:
        raise stale
    if stamp(movie) != item["foundFor"]:
        raise stale
    if item["url"] is not None and not is_release_url(item["url"]):
        raise stale
    return lookup, movie


async def apply_plan(
    db: AsyncSession,
    saved: dict[str, Any],
    expected: str,
    by: Profile,
    approved: dict[str, int] = APPROVED,
) -> Settled:
    """Write the plan if its hash is ``expected``, its counts are the ``approved`` ones and
    every disc is still as it read them; otherwise stop, having written nothing."""
    if plan_hash(saved) != expected:
        raise SystemExit("The plan is not the one whose hash was given. Nothing was written.")
    found = counts(saved["settle"])
    if found != approved:
        raise SystemExit(
            f"The plan holds {found}, not the approved {approved}. Nothing was written."
        )
    locked = [(item, *await _locked(db, item)) for item in saved["settle"]]
    now = utcnow()
    result = Settled()
    for item, lookup, movie in locked:
        before = {"status": lookup.status, "note": lookup.note}
        if item["url"] is None:
            lookup.status = "skipped"
            await prune_candidates(db, lookup)
            result.skips += 1
        else:
            lookup.status = "accepted"
            lookup.accepted_url = item["url"]
            lookup.how = "auto"
            lookup.attempts = 0
            lookup.last_error = None
            result.pages += 1
        lookup.found_for = stamp(movie)
        lookup.decided_utc = now
        lookup.note = item["why"]
        record_action(
            db,
            user_id=by.id,
            action_type="update",
            target_table="spec_lookups",
            target_id=lookup.id,
            changes={
                "status": {"from": before["status"], "to": lookup.status},
                "note": {"from": before["note"], "to": lookup.note},
                "acceptedUrl": item["url"],
                "settledBy": "rule",
                "rule": item["rule"],
                "atWordOf": WORD,
            },
        )
    await db.commit()
    return result


async def _owner(db: AsyncSession) -> Profile:
    owner = await db.scalar(select(Profile).where(Profile.display_name == "Craig"))
    if owner is None:
        raise SystemExit("No profile named Craig. Nothing was written.")
    return owner


async def run_plan(out: Path) -> int:
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    try:
        async with async_sessionmaker(engine, expire_on_commit=False)() as db:
            plan = await plan_settling(db)
            await db.rollback()
    finally:
        await engine.dispose()
    saved = plan.saved()
    out.write_text(json.dumps(saved, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for rule, count in sorted(Counter(item["rule"] for item in plan.settle).items()):
        print(f"  {rule:<18} {count}")
    print(f"Waiting {plan.waiting}; settled {counts(plan.settle)}; approved {APPROVED}")
    print(f"Plan saved to {out}\nHash {plan_hash(saved)}")
    print("Nothing was written. `apply --plan … --hash …` writes it, at the owner's word.")
    return 0


async def run_apply(plan_path: Path, expected: str) -> int:
    saved = json.loads(plan_path.read_text(encoding="utf-8"))
    if saved.get("version") != PLAN_VERSION:
        raise SystemExit(f"Plan version {saved.get('version')}, expected {PLAN_VERSION}")
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    try:
        async with async_sessionmaker(engine, expire_on_commit=False)() as db:
            result = await apply_plan(db, saved, expected, await _owner(db))
    finally:
        await engine.dispose()
    print(f"Pages chosen {result.pages}; skipped {result.skips}. Nothing was fetched.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="decide every waiting disc; write nothing")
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
