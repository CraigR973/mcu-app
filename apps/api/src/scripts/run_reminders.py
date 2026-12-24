"""The reminder pass, as a command — **the second thing the Railway cron runs.**

`POST /api/v1/notifications/run-reminders` is the same work behind `AdminUser`, and for
the reason in `daily_scrape.py` a cron cannot call it. Until this existed, *every* reminder
in the app — sale seasons, upcoming releases, overdue loans — waited for a person to press
a button. `DECISIONS.md` #119.

    PYTHONPATH=apps/api apps/api/.venv/bin/python3.12 \\
        -m src.scripts.run_reminders --no-deliver
    PYTHONPATH=apps/api apps/api/.venv/bin/python3.12 \\
        -m src.scripts.run_reminders

**Daily is the right schedule, and a double fire is harmless**: each sender checks its
`notified` flag before setting it, and `queue_notification` deduplicates on `dedupe_key`,
so running twice sends nothing twice.

``--as-of`` is what makes §5.11's acceptance testable — *"test date set 2 weeks before a
seeded event triggers a reminder"* — and it is also how a missed day is caught up. It
cannot be pushed past today: reminding somebody about a sale that has not been announced
is not a feature.

**Since Batch X2 it also runs the daily check** (`services/health_checks.py`): every job's
heartbeat, the eBay scan, each person's notifications, readiness, the database's size, PIN
locks and identification's doubts, each result recorded, and one push to Craig for each new
problem, delivered with the morning's reminders. Problems found do not fail the job; the job
fails only when it could not do its own work.

**Since Batch X5 it also keeps the watch history current**: each person with a Letterboxd
username is synced once a week (``letterboxd.sync_due``, ``trigger = cron``), so a 50-entry
feed never runs out between syncs. A failed sync is recorded on its run and never fails the
job. The job has no TMDB token, so a film it gives a row keeps the feed's title and year
until a Sync now in the app fills it in.

**Since AG1 (CR49-01) every step after the reminders' own work is guarded.** The watch-history
sync runs on a session of its own, and it, the cinema refresh, the cinema check and the cinema
digest each run inside :func:`_phase`: an exception in one is printed with its traceback and the
next step still runs. Wave 2's review proved that one person's failed sync used to stop the
other person's sync, delivery, the heartbeat, the cinema refresh and the digest. The reminders,
the daily check and the delivery stay unguarded: they are this job's own work, and their
failure is the job's failure.

**Since AS1 (CR56-01, amending #384 in DECISIONS #453) the daily push and the daily check are
named guarded steps too.** Wave 3 proved that one person's failing read in the daily Needs you
push, or any one of the daily checks raising, stopped the whole morning before its first
commit: no reminders, no cinema programme, no alarm. Now each person in the push and each check
is guarded inside its own function, and the push and the check each run inside
:func:`_step_in`, a guard on the job's own session with a savepoint, so even a failure of the
step as a whole rolls back only that step and the overdue-loan reminders queued before it are
committed. Their failures are on the heartbeat: the step's name, each person skipped and each
check that raised. The reminders' own senders and the delivery stay unguarded, as #384 had it:
they are this job's own queries, and their failure is the job's failure. Something outside the
job watches it too: the eBay job pushes the admin when this job's beat, or the daily check's,
is older than 26 hours (``services/morning_watch.py``, DS57-02).

**Since AG2 (DS50-01, DS50-05) the job says what failed, and runs the TMDB refresh.** Its
heartbeat carries a failure figure: the steps that failed, each person's failed sync and each
push that failed, written again at the end if a later step failed, so the next daily check names
a morning that went wrong. The TMDB six-month refresh moved here from the release calendar's
read, which nothing guaranteed would happen; it beats as ``tmdb-refresh``.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import traceback
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import date

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from src.clock import utc_today, utcnow
from src.config import settings
from src.services import heartbeat
from src.services.cinema_digest.delivery import deliver as deliver_cinema_digest
from src.services.cinemas.refresh import refresh_due
from src.services.health_checks import CheckSummary, run_cinema_check, run_daily_check
from src.services.letterboxd.sync import SyncResult, sync_due
from src.services.notifications import deliver_pending
from src.services.push_transport import push_sender
from src.services.reminders import ReminderSummary, notify_needs_you, run_reminders
from src.services.tmdb_refresh import StaleRefreshResult, refresh_stale_fields
from src.tmdb import TMDBClient


def report(
    summary: ReminderSummary,
    *,
    delivered: int,
    failed: int,
    deliver: bool,
    check: CheckSummary | None = None,
    synced: list[SyncResult] | None = None,
) -> int:
    """Print what the pass did and return the exit code the cron will see.

    Separated from the run for the same reason as `daily_scrape.report`: the exit code is
    the only thing a scheduler reads, so it is the thing worth a test.
    """
    print(f"reminder pass complete for {summary.as_of}")
    print(f"  sale events:     {summary.sale_events}")
    print(f"  releases:        {summary.releases}")
    print(f"  overdue loans:   {summary.overdue_loans}")
    print(f"  cinema trips:    {summary.cinema_trips}")
    print(f"  movie nights:    {summary.movie_nights}")
    print(f"  needs you:       {summary.needs_you}")
    if summary.needs_you_failed:
        print(f"  needs you failed: {summary.needs_you_failed}", file=sys.stderr)
    print(f"  seasons seeded:  {summary.seasons_seeded}")
    print(f"  queued:          {summary.queued}")
    print(f"  delivered:       {delivered}" if deliver else "  delivered:       (skipped)")
    if check is not None:
        print(f"daily check:       {check.checked} checks, {check.problems} problems")
        for name in check.failed:
            print(f"  check failed:    {name}", file=sys.stderr)
        for message in check.new or []:
            print(f"  new:             {message}")
    for result in synced or []:
        run = result.run
        outcome = run.error or f"{run.written} written of {run.entries}"
        print(f"watch history:     {outcome}")

    # Gotcha 16 again: a delivery failure must not hide behind the queued count above it.
    if failed:
        print(f"  failed:          {failed}", file=sys.stderr)
        return 1
    return 0


async def _phase[T](
    name: str, step: Callable[[], Awaitable[T]], fallback: T, failed: list[str] | None = None
) -> T:
    """Run one guarded step of the morning: a failure is printed, and the job carries on.

    AG1 (CR49-01): one step's exception must never skip the steps after it. The step builds
    its own session, so nothing it leaves half-done reaches the next one. AG2: the step's name
    is added to ``failed``, which the job's heartbeat counts.
    """
    try:
        return await step()
    except Exception as exc:  # noqa: BLE001 - a guarded phase never stops the morning
        print(f"{name}: failed, {type(exc).__name__}: {exc}", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        if failed is not None:
            failed.append(name)
        return fallback


async def _step_in[T](
    db: AsyncSession, name: str, step: Callable[[], Awaitable[T]], fallback: T, failed: list[str]
) -> T:
    """A guarded step on the job's own session (AS1, CR56-01): :func:`_phase` with a savepoint.

    The daily push and the daily check share the session the reminders queued their rows on,
    so they are committed together. A bare ``try`` would not do: a database error leaves the
    transaction unusable, and the commit after it would lose the reminders too. Inside a
    savepoint, a failure rolls back the step alone; its name is printed and counted.
    """
    try:
        async with db.begin_nested():
            return await step()
    except Exception as exc:  # noqa: BLE001 - a guarded step never stops the morning
        print(f"{name}: failed, {type(exc).__name__}: {exc}", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        failed.append(name)
        return fallback


@dataclass
class _Others:
    """What failed inside a step that itself ran (AG2, AS1): counted on the heartbeat."""

    #: People the daily push skipped (AS1).
    needs_you: int = 0
    #: Daily checks that raised, by name (AS1).
    checks: list[str] = field(default_factory=list)
    #: Each person's failed watch-history sync (AG2).
    syncs: int = 0
    #: Each push that failed to send (AG2).
    pushes: int = 0

    @property
    def count(self) -> int:
        return self.needs_you + len(self.checks) + self.syncs + self.pushes


async def _beat_morning(engine: AsyncEngine, failed: list[str], others: _Others) -> None:
    """The 08:00 job's heartbeat (AG2): what failed this morning, counted (AS1: each person
    the daily push skipped and each daily check that raised, too)."""
    failures = len(failed) + others.count
    async with AsyncSession(engine, expire_on_commit=False) as db:
        await heartbeat.beat(
            db,
            heartbeat.REMINDERS,
            f"ran, {failures} failed" if failures else "ran",
            failures=failures,
            detail={
                "failedSteps": list(failed),
                "otherFailures": others.count,
                "needsYouFailed": others.needs_you,
                "checksFailed": list(others.checks),
            },
        )


async def _refresh_tmdb(engine: AsyncEngine) -> StaleRefreshResult | None:
    """TMDB's details again for the films oldest past 150 days, and those never synced (AG2).

    Moved from the release calendar's read (X12c), which ran only when someone opened
    Releases, so nothing made sure it ran at all (DS50-05). One TMDB call a film, at most
    100 a morning. Its heartbeat counts each film TMDB would not give.
    """
    async with AsyncSession(engine, expire_on_commit=False) as db:
        if not settings.tmdb_read_token:
            await heartbeat.beat(db, heartbeat.TMDB, "no TMDB token", failures=1)
            return None
        async with TMDBClient() as tmdb:
            result = await refresh_stale_fields(db, tmdb, now=utcnow())
        await heartbeat.beat(
            db,
            heartbeat.TMDB,
            f"{result.refreshed} refreshed, {result.remaining} still due",
            failures=result.failed,
            detail={"errors": result.errors[:5]},
        )
    return result


async def _sync_watch_history(engine: AsyncEngine) -> list[SyncResult]:
    """The weekly Letterboxd sync on a session of its own (X5, guarded since AG1)."""
    async with AsyncSession(engine, expire_on_commit=False) as db:
        return await sync_due(db, now=utcnow())


async def _cinema_check(engine: AsyncEngine) -> CheckSummary:
    async with AsyncSession(engine, expire_on_commit=False) as db:
        cinema_check = await run_cinema_check(db)
        await db.commit()
    return cinema_check


async def _run(*, as_of: date | None, deliver: bool) -> int:
    engine = create_async_engine(settings.database_url)
    try:
        failed_steps: list[str] = []
        async with AsyncSession(engine, expire_on_commit=False) as db:
            # The job's own work (#384): its senders' failure is the job's failure.
            summary = await run_reminders(db, as_of=as_of, daily_push=False)
            # AS1 (CR56-01): the daily push and the daily check are named guarded steps, each
            # person and each check guarded inside them, so neither can stop the morning.
            await _step_in(
                db,
                "daily push",
                lambda: notify_needs_you(db, as_of=summary.as_of, now=utcnow(), summary=summary),
                None,
                failed_steps,
            )
            # Batch X2: the daily check, queued before delivery so its pushes go out now.
            check = await _step_in(
                db, "daily check", lambda: run_daily_check(db), CheckSummary(), failed_steps
            )
            await db.commit()
            # Batch X5: the weekly watch-history sync, each run recorded on its own row. AG1:
            # on a session of its own, and guarded, so a failure cannot skip what follows.
            synced = await _phase(
                "watch history",
                lambda: _sync_watch_history(engine),
                list[SyncResult](),
                failed_steps,
            )
            failed_syncs = sum(1 for result in synced if result.run.error)
            delivered = 0
            failed = 0
            if deliver:
                async with push_sender() as sender:
                    delivery = await deliver_pending(db, sender=sender)
                    delivered = delivery.sent
                    failed = delivery.failed
            await db.commit()
        others = _Others(
            needs_you=summary.needs_you_failed,
            checks=list(check.failed),
            syncs=failed_syncs,
            pushes=failed,
        )
        await _beat_morning(engine, failed_steps, others)
        early_failures = len(failed_steps)
        # AB6: independent sessions after delivery/commit. Disabled venue seeds cause
        # zero source requests. Cinema status is separate from the reminder exit code.
        cinema = await _phase(
            "cinema programme", lambda: refresh_due(engine), {"status": "failed"}, failed_steps
        )
        print(f"cinema programme:  {cinema['status']}")
        # The ODEON fast lane (#381): the cinema rows again, now that today's run is written, so a
        # cinema that failed this morning reaches Craig this morning, not tomorrow.
        cinema_check = await _phase(
            "cinema check", lambda: _cinema_check(engine), CheckSummary(), failed_steps
        )
        print(f"cinema check:      {cinema_check.problems} problems")
        for message in cinema_check.new or []:
            print(f"  new:             {message}")
        if deliver:
            async with push_sender() as sender:
                cinema_delivery = await _phase(
                    "cinema digest",
                    lambda: deliver_cinema_digest(engine, sender),
                    None,
                    failed_steps,
                )
                if cinema_delivery is not None:
                    delivered += cinema_delivery.sent
                    failed += cinema_delivery.failed
                if cinema_check.new:
                    async with AsyncSession(engine, expire_on_commit=False) as db:
                        attention = await deliver_pending(db, sender=sender)
                        await db.commit()
                    delivered += attention.sent
                    failed += attention.failed
        # AG2 (DS50-05): last, so a slow TMDB never holds the digest back.
        tmdb = await _phase("TMDB refresh", lambda: _refresh_tmdb(engine), None, failed_steps)
        if tmdb is not None:
            print(f"TMDB refresh:      {tmdb.refreshed} refreshed, {tmdb.failed} failed")
        if len(failed_steps) > early_failures:
            # A later step failed: the heartbeat says so, for tomorrow's check to name.
            others.pushes = failed
            await _phase(
                "heartbeat",
                lambda: _beat_morning(engine, failed_steps, others),
                None,
            )
    finally:
        await engine.dispose()
    return report(
        summary, delivered=delivered, failed=failed, deliver=deliver, check=check, synced=synced
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run every reminder sender, then deliver what is due."
    )
    parser.add_argument(
        "--as-of",
        type=date.fromisoformat,
        default=None,
        help="The calendar day the reminders are about (YYYY-MM-DD, default: today UTC)",
    )
    parser.add_argument(
        "--no-deliver",
        action="store_true",
        help="Queue the reminders but send nothing — leaves the outbox for a later pass",
    )
    args = parser.parse_args()
    if args.as_of is not None and args.as_of > utc_today():
        parser.error("--as-of cannot be in the future")
    return asyncio.run(_run(as_of=args.as_of, deliver=not args.no_deliver))


if __name__ == "__main__":
    raise SystemExit(main())
