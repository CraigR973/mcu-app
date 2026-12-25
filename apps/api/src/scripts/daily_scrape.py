"""§5.5's nightly pass, as a command — **what the Railway cron actually runs.**

`POST /api/v1/scrapers/daily` does the same work, but it is `AdminUser`-authed and an
access token lives 24 hours (`auth.py`), so a cron container has no way to call it: no
browser, no login, nothing to refresh. Batches 11 and 20 shipped the endpoint and left
this half unbuilt, which made "wire the cron" an owner action nobody could complete.
`DECISIONS.md` #119 is the record.

The pattern is `refresh_completion_sets.py`'s, and for #60's reason: scheduling should be
one console action rather than a piece of engineering. Both are true here — the container
already holds `DATABASE_URL` and the VAPID keys, so this needs no credential of its own
and adds no second authentication path to the API.

    PYTHONPATH=apps/api apps/api/.venv/bin/python3.12 \\
        -m src.scripts.daily_scrape --dry-run
    PYTHONPATH=apps/api apps/api/.venv/bin/python3.12 \\
        -m src.scripts.daily_scrape

**``--dry-run`` makes live requests and writes nothing.** That is the opposite of harmless
— it is a rehearsal against real shops — so it is opt-in here exactly as it is opt-out on
the endpoint. A scheduled job whose whole purpose is to write must not default to writing
nothing: a cron that quietly did nothing every night is indistinguishable from one that
works.
"""

from __future__ import annotations

import argparse
import asyncio
import sys

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from src.config import settings
from src.models.health import JobHeartbeat
from src.models.price_history import RETENTION_DAYS
from src.services import heartbeat
from src.services.push_transport import push_sender
from src.services.scraping.daily import DailyRunSummary, failure_records, run_daily_scrape
from src.services.scraping.deals_runner import (
    SALE_PAGE_PAUSE_SECONDS,
    DealsRunSummary,
    nightly_detail,
    nightly_outcome,
    run_deals_scrape,
)


def report(summary: DailyRunSummary, *, dry_run: bool) -> int:
    """Print what the night did and return the exit code the cron will see.

    Separated from the run so the exit code can be tested without a database. It is the
    part worth testing: a cron that exits 0 after a failed night is the same silence as a
    cron that never fired.
    """
    result = summary.scrape
    attempted = sum(1 for o in result.outcomes if not o.skipped and not o.not_stocked)

    print(f"{'DRY RUN — ' if dry_run else ''}daily scrape complete")
    print(f"  run id:        {summary.run_id}")
    print(f"  attempted:     {attempted}")
    print(f"  written:       {result.written}")
    print(f"  not stocked:   {result.not_stocked}")
    # Batch 20b: refusals are among the failures below, but never count towards a shop
    # being switched off. The count says how many of them were the shop saying no.
    print(f"  refused:       {result.refused}")
    # Batch 20b, second half: each refused request waited for the shop before its retry,
    # and this says how many of those retries the shop then answered.
    print(f"  retried:       {len(result.retried)} after a wait, {result.got_through} got through")
    print(f"  skipped:       {result.skipped}")
    print(f"  alerts queued: {summary.alerts_queued}")
    print(f"  pushes sent:   {summary.pushes_sent}")
    if summary.aggregation is not None:
        rollup = summary.aggregation
        print(
            f"  rolled up:     {rollup.raw_rows_removed} checks into "
            f"{rollup.rows_written} daily rows across {rollup.days_aggregated} days"
        )

    # Counted explicitly and printed last, per gotcha 16: read the failure count rather
    # than trusting the success lines above it. A partial night is still a real night —
    # the run row is written either way — so this reports rather than raises.
    failures = failure_records(result)
    if failures:
        print(f"  failures:      {len(failures)}", file=sys.stderr)
        for record in failures:
            line = f"    - {record['retailer']}: {record['wanted']} — {record['reason']}"
            print(line, file=sys.stderr)
    else:
        print("  failures:      0")
    # Batch X2 (DS44-01; #240: refusals are not failures). A night on which shops only said
    # no exits 0, so Railway's "Crashed" means a crash again: before X2 the job showed
    # Crashed every night from 30 Sep, and a real failure would have looked the same.
    return 1 if real_failures(summary) else 0


def report_deals(deals: DealsRunSummary | None, error: str | None) -> int:
    """Print the night's sale-page check (AP1, #438) and return what it adds to the exit code.

    **A shop's sale page failing is not the job failing.** A page that moved, a sale that
    ended or a shop that refused is reported on its own line and leaves the exit code alone:
    Powerhouse's stale sale page alone would otherwise turn every night red, which is what X2
    undid for refusals. Only the check itself breaking (``error``) counts, as 1.
    """
    if error is not None:
        print(f"  sale pages:    failed — {error}", file=sys.stderr)
        return 1
    if deals is None:
        return 0
    print(
        f"  sale pages:    {deals.written} deals from {deals.retailers_with_deals} shops, "
        f"{deals.skipped_owned} already owned"
    )
    for outcome in deals.outcomes:
        if outcome.ok:
            line = f"{outcome.pages_read} pages, {outcome.found} found, {outcome.kept} kept"
            if outcome.stop_reason:
                line += f" — {outcome.stop_reason}"
        else:
            line = outcome.error or "no usable result"
        print(f"    - {outcome.retailer}: {line}")
    return 0


def real_failures(summary: DailyRunSummary) -> int:
    """Failed requests that were not a shop refusing: what the exit code is about."""
    return sum(
        1
        for outcome in summary.scrape.outcomes
        if not (outcome.ok or outcome.skipped or outcome.not_stocked or outcome.no_results)
        and not outcome.refused
    )


def outcome_word(summary: DailyRunSummary) -> str:
    """The night in a few words, for the job's heartbeat."""
    failed = real_failures(summary)
    return f"ran, {failed} failed" if failed else "ran"


async def _run(*, dry_run: bool, retention_days: int) -> int:
    # Checked before reuse (Batch 20b): a refused night waits up to 90 seconds a want with
    # no transaction open, and a pooled connection can be dropped in the quiet.
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    try:
        async with AsyncSession(engine, expire_on_commit=False) as db:
            async with push_sender() as sender:
                summary = await run_daily_scrape(
                    db,
                    sender=sender,
                    trigger="cron",
                    dry_run=dry_run,
                    retention_days=retention_days,
                )
            await db.commit()
            if not dry_run:
                # AG2: the failure figure is what the exit code is about, the real failures.
                await heartbeat.beat(
                    db, heartbeat.SCRAPE, outcome_word(summary), failures=real_failures(summary)
                )
            deals, deals_error = await _sale_pages(db, dry_run=dry_run)
            if not dry_run:
                await beat_sale_check(db, deals, deals_error)
    finally:
        await engine.dispose()
    code = report(summary, dry_run=dry_run)
    return max(code, report_deals(deals, deals_error))


async def _sale_pages(
    db: AsyncSession, *, dry_run: bool
) -> tuple[DealsRunSummary | None, str | None]:
    """AP1 (#438): the sale-page check, nightly, after the price check has been saved.

    Until AP1 only the button on /retailers ran it, and a deal expires two days after it was
    last seen (X1), so one tap's deals were gone in two days. It runs after the price night is
    committed, so its breaking cannot cost the night's prices, and after one pause, so the
    first sale page is not asked for in the same breath as the shop's last search.
    """
    await asyncio.sleep(SALE_PAGE_PAUSE_SECONDS)
    try:
        return await run_deals_scrape(db, dry_run=dry_run), None
    except Exception as exc:  # reported and counted; the price night is already saved
        await db.rollback()
        return None, str(exc)[:500]


async def beat_sale_check(
    db: AsyncSession, deals: DealsRunSummary | None, error: str | None
) -> None:
    """AS2 (DS57-01): the sale check's own heartbeat, **after it has run**.

    Until AS2 the job's one beat came before the sale check, so a check that broke, or a shop
    whose sale page moved, still read "ran". This beat counts the check breaking as its failure
    (what the exit code is about) and carries each shop's night, which the daily check reads:
    a shop that kept deals last week and none for two nights is named, and the freshness
    check compares the page against this run.
    """
    previous = await db.get(JobHeartbeat, heartbeat.SALES)
    await heartbeat.beat(
        db,
        heartbeat.SALES,
        nightly_outcome(deals, error),
        failures=1 if error is not None else 0,
        detail=nightly_detail(deals, previous.detail if previous is not None else None),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the nightly scrape, alert and roll-up pass.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Make the live requests and report what would happen, without writing",
    )
    parser.add_argument(
        "--retention-days",
        type=int,
        default=RETENTION_DAYS,
        help=f"Roll checks older than this into price_history_daily (default: {RETENTION_DAYS})",
    )
    args = parser.parse_args()
    if args.retention_days < 1:
        parser.error("--retention-days must be at least 1")
    return asyncio.run(_run(dry_run=args.dry_run, retention_days=args.retention_days))


if __name__ == "__main__":
    raise SystemExit(main())
