"""The 08:00 job, watched from outside it — AS1 (DS57-02).

**Every other job's silence is caught by the daily check; the daily check runs inside the 08:00
job, so that job's own silence was caught by nothing that runs.** Wave 3 found the only signal
was Home's "The daily check hasn't run", shown on read after 26 hours: a morning with no pushes
for anyone, no cinema programme and no alarm, until the admin happened to open the app a day
later. One person's bad row was one way in (CR56-01); Railway's cron not firing, a failed deploy
of that one service, a missing variable or a database refusing at 08:00 are others.

So a second process watches it: the eBay job (``cron-ebay``, its own Railway service, every two
hours) calls :func:`watch_the_morning` first, before eBay is even asked. When the 08:00 job's
beat, or the daily check's last run, is older than :data:`STALE_AFTER` (the 26 hours Home's line
uses), each admin is pushed **once**: the dedupe key carries the day of the last good run, so
every later eBay run in the same silence writes nothing new, and the next silence, after the job
has run again, is a new push. The push is delivered at once, to the admin alone, because waiting
for the next morning's delivery would be waiting on the job that stopped; a push held by quiet
hours goes at the first eBay run after they end.

**The daily check's last run** is the last time it recorded its rows: the newest
``health_checks.checked_utc`` outside the cinema rows, which the job's after-refresh cinema pass
also writes. The job's beat says whether the job ran; this says whether its check did, which a
morning that beats but whose check step failed would otherwise hide.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

import structlog
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.health import HealthCheck, JobHeartbeat
from src.models.notification import NotificationCategory
from src.models.profile import Profile, UserRole
from src.services import heartbeat
from src.services.health_checks import CHECK_STALE_AFTER, CINEMA_SCOPE, moment
from src.services.notifications import PushSender, deliver_pending, queue_notification

logger = structlog.get_logger(__name__)

#: Older than this and the watcher speaks: the same 26 hours as Home's "hasn't run" line.
STALE_AFTER = CHECK_STALE_AFTER
#: The dedupe key's stem; the day of the last good run and the admin follow it.
KEY_PREFIX = "morning-watch"


@dataclass
class WatchResult:
    """What one look found: the beats past 26 hours, and the pushes written and sent."""

    stale: list[str] = field(default_factory=list)
    queued: int = 0
    sent: int = 0
    failed: int = 0


async def last_daily_check(db: AsyncSession) -> datetime | None:
    """When the daily check last recorded its rows (not the cinema pass after the refresh)."""
    last: datetime | None = await db.scalar(
        select(func.max(HealthCheck.checked_utc)).where(
            HealthCheck.check_key.not_like(f"{CINEMA_SCOPE}%")
        )
    )
    return last


def _since(last: datetime | None) -> str:
    return f"since {moment(last)} UTC" if last is not None else "yet"


async def watch_the_morning(db: AsyncSession, *, now: datetime, sender: PushSender) -> WatchResult:
    """Push each admin once when the 08:00 job, or its daily check, is past 26 hours quiet."""
    result = WatchResult()
    row = await db.get(JobHeartbeat, heartbeat.REMINDERS)
    job_last = row.beat_utc if row is not None else None
    check_last = await last_daily_check(db)
    job_stale = job_last is None or job_last < now - STALE_AFTER
    check_stale = check_last is None or check_last < now - STALE_AFTER
    if not job_stale and not check_stale:
        return result

    if job_stale:
        result.stale.append(heartbeat.REMINDERS)
        body = (
            f"The 08:00 job hasn't run {_since(job_last)}: no reminders, daily push, daily check "
            "or cinema programme since. Check it in Railway."
        )
    if check_stale:
        result.stale.append("daily-check")
    if check_stale and not job_stale:
        body = (
            f"The daily check hasn't run {_since(check_last)}, though the 08:00 job has. "
            "Check the 08:00 job's log in Railway."
        )
    # One silence, one push: both go quiet together when the job stops, so the key is the day
    # of the earliest last good run among the quiet ones, not one key each.
    lasts = [
        last
        for stale, last in ((job_stale, job_last), (check_stale, check_last))
        if stale and last is not None
    ]
    episode = f"{min(lasts):%Y-%m-%d}" if lasts else "never"

    admins = (
        await db.scalars(
            select(Profile.id).where(
                Profile.role == UserRole.admin,
                Profile.deleted_at.is_(None),
                Profile.is_active.is_(True),
            )
        )
    ).all()
    for admin in admins:
        written = await queue_notification(
            db,
            user_id=admin,
            category=NotificationCategory.attention,
            title="Needs attention",
            body=body,
            url="/",
            dedupe_key=f"{KEY_PREFIX}:{episode}:{admin}",
            now=now,
        )
        result.queued += written is not None
    await db.commit()
    # Delivered now, to the admins alone: the morning's delivery is what stopped.
    for admin in admins:
        delivery = await deliver_pending(db, sender=sender, now=now, user_id=admin)
        result.sent += delivery.sent
        result.failed += delivery.failed
    await db.commit()
    logger.warning(
        "morning_watch_stale",
        stale=result.stale,
        queued=result.queued,
        sent=result.sent,
        failed=result.failed,
    )
    return result
