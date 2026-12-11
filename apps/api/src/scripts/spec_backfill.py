"""One Blu-ray.com backfill batch — Batch T7, `DECISIONS.md` #202 within #110.

The nightly job, and how a first batch is run by hand:

    PYTHONPATH=apps/api apps/api/.venv/bin/python3.12 -m src.scripts.spec_backfill

It needs ``DATABASE_URL``, and ``BRAVE_SEARCH_API_KEY`` to search. Without the key it still
fetches pages Craig has chosen. It searches up to 150 discs, then fetches up to 150 accepted
pages five seconds apart, and **stops everything on a 403 or 429 from Blu-ray.com**, which
only an owner decision undoes.

**Then the reviews batch** (Batch V9, `DECISIONS.md` #241): Brave searches for wanted
films' reviews on Blu-ray.com and AVForums, then up to 150 Blu-ray.com pages read for their
review scores, owned films' from their spec pages. It runs in this process, after the spec
batch, so no two requests to Blu-ray.com are ever less than five seconds apart.

**First, what was found for another film is forgotten** (AG4, `services/found_for.py`): every
review, eBay value, used listing and disc page whose film has changed since, so both batches look
them up again. Past 50 rows it forgets nothing and the job counts a failure, for the daily check.

It **exits non-zero** when a batch stopped on errors or the integration is halted, so a job
that quietly did nothing does not look like a quiet night.
"""

from __future__ import annotations

import asyncio
import sys

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import AsyncSessionLocal
from src.models.reviews import ReviewRun
from src.models.specs_backfill import SpecRun
from src.services import heartbeat
from src.services.found_for import nightly_sweep
from src.services.imdb_ratings import refresh_ratings
from src.services.reviews import batch as reviews
from src.services.specs.backfill import (
    Coverage,
    StartOutcome,
    coverage,
    start_run,
    uk_titles_from,
    work_run,
)
from src.services.specs.search import BraveSearch
from src.tmdb import TMDBClient

_NOT_STARTED = {
    "running": "Another batch is running; nothing was done.",
    "halted": "The Blu-ray.com integration is halted (DECISIONS.md #110); nothing was done.",
    "nothing_due": "Nothing to search for or fetch; nothing was done.",
}


def report(outcome: StartOutcome, run: SpecRun | None, counts: Coverage) -> int:
    """Print what happened and where the backfill stands; return the exit code."""
    if run is None:
        print(_NOT_STARTED.get(outcome.reason, outcome.reason))
    else:
        print(f"spec batch {run.status}")
        print(f"  Brave searches: {run.searches} of {run.search_budget}")
        print(f"  discs searched: {run.searched}")
        print(
            f"    again:        {run.searched_again}, film identified since; "
            f"{run.settled_again} of them accepted"
        )
        print(f"    accepted:     {run.accepted}")
        print(f"    for Craig:    {run.queued}")
        print(f"    nothing:      {run.no_match}")
        print(f"    restored:     {run.restored} (10 Sep specs, UK page confirmed)")
        print(f"  pages fetched:  {run.fetched} of {run.fetch_budget}")
        print(f"    specs saved:  {run.applied}")
        print(f"    sent back:    {run.sent_back}")
        print(f"    failed:       {run.fetch_failed}")
        if run.last_error:
            print(f"  note: {run.last_error}")
    print(
        f"coverage: {counts.with_specs} of {counts.discs} Blu-ray and 4K discs have specs; "
        f"{counts.accepted} waiting to be fetched, {counts.needs_you + counts.no_match} for "
        f"Craig, {counts.skipped} skipped, {counts.not_searched} not searched yet"
    )
    failed = outcome.reason == "halted" or (run is not None and run.status in ("stopped", "halted"))
    return 1 if failed else 0


def report_reviews(run: ReviewRun | None) -> int:
    """Print what the reviews batch did; return its exit code (V9)."""
    if run is None:
        print("reviews: another batch is running; nothing was done.")
        return 0
    print(f"review batch {run.status}")
    print(f"  Brave searches: {run.searches}")
    print(f"  reviews found:  {run.found}")
    print(f"  pages read:     {run.fetched} of {reviews.FETCHES_PER_RUN}")
    print(f"    scored:       {run.scored}")
    print(f"    no review:    {run.no_review}")
    if run.last_error:
        print(f"  note: {run.last_error}")
    return 1 if run.status in ("stopped", "halted") else 0


async def sweep(db: AsyncSession) -> tuple[int, str | None]:
    """AG4's catch-all, guarded: its exit code and what went wrong, if anything."""
    try:
        forgotten = await nightly_sweep(db)
    except Exception as exc:  # noqa: BLE001 - preserve the batches; fail this nightly pass
        await db.rollback()
        error = f"{type(exc).__name__}: {exc}"[:300]
        print(f"Found for another film: the sweep failed: {error}", file=sys.stderr)
        return 1, error
    counts = ", ".join(f"{table} {count}" for table, count in forgotten.counts.items() if count)
    if forgotten.refused:
        error = (
            f"{forgotten.total} rows answer another film, over the {forgotten.limit} the nightly "
            f"sweep forgets on its own; nothing forgotten ({counts})"
        )
        print(f"Found for another film: {error}", file=sys.stderr)
        return 1, error
    print(
        f"Found for another film: {forgotten.total} forgotten" + (f" ({counts})" if counts else "")
    )
    return 0, None


async def main() -> int:
    async with (
        BraveSearch() as brave,
        httpx.AsyncClient() as client,
        AsyncSessionLocal() as db,
        TMDBClient() as tmdb,
    ):
        sweep_code, sweep_error = await sweep(db)
        imdb_code = 0
        imdb_error = None
        try:
            ratings = await refresh_ratings(db, client)
            print(f"IMDb ratings: {ratings.updated} records, {ratings.matched} matched ids")
        except Exception as exc:  # noqa: BLE001 - preserve other jobs; fail this nightly pass
            await db.rollback()
            imdb_code = 1
            imdb_error = f"{type(exc).__name__}: {exc}"[:300]
            print(f"IMDb ratings failed: {imdb_error}", file=sys.stderr)
        # AI1: the harder search needs UK titles, so it runs only where TMDB is set up.
        uk_title = uk_titles_from(tmdb)
        outcome = await start_run(
            db, trigger="job", search_configured=brave.configured, uk_titles=uk_title is not None
        )
        run = (
            await work_run(db, outcome.run.id, searcher=brave, client=client, uk_title=uk_title)
            if outcome.run
            else None
        )
        counts = await coverage(db)
        code = report(outcome, run, counts)
        # Batch X2: a beat whatever happened, so "nothing due" reads differently from stopped.
        done = run.status if run is not None else outcome.reason
        await heartbeat.beat(
            db,
            heartbeat.SPECS,
            "IMDb ratings failed" if imdb_code else done.replace("_", " "),
            # AG2: the failure figure counts what the exit code is about.
            failures=sweep_code + imdb_code + (1 if code else 0),
            detail={"imdbError": imdb_error, "foundForError": sweep_error},
        )
        # Its own Brave client, so its run counts only its own searches.
        async with BraveSearch() as review_brave:
            review_run = await reviews.start_run(db, trigger="job")
            if review_run is not None:
                review_run = await reviews.work_run(
                    db, review_run, searcher=review_brave, client=client
                )
    return max(sweep_code, imdb_code, code, report_reviews(review_run))


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
