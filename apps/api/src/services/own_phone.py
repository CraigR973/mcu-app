"""What the app may say of somebody's own phone (#429).

Home tells a person when their phone is not getting notifications (AG3, UX54-02), the daily check
tells the admin (X2), and a movie night says whether somebody who has finished picking will hear of
a match (AL4, #422). All three are worked out here, as they are read. **Nothing is stored.**

What became of a push already written, for the others to see, is `services/told.py`.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.notification import (
    DEFERRED_DIGEST,
    DEFERRED_QUIET_HOURS,
    SUPPRESSED_NO_SUBSCRIPTIONS,
    Notification,
    NotificationCategory,
    NotificationStatus,
    PushSubscription,
)
from src.models.profile import Profile
from src.schemas.told import WhyNotTold
from src.services.notifications import (
    get_or_create_preferences,
    scheduled_delivery,
    switched_off,
)

#: A person's notifications looked at: those of the last three days.
NOTIFICATION_WINDOW = timedelta(days=3)

_HELD: dict[str, WhyNotTold] = {
    DEFERRED_QUIET_HOURS: "quietHours",
    DEFERRED_DIGEST: "dailyRoundUp",
}


async def notification_trouble(
    db: AsyncSession, person: Profile, now: datetime
) -> tuple[str, int] | None:
    """Why this person's phone is not getting notifications, or None when it is.

    ``("noDevice", 0)``: no live device. ``("undelivered", n)``: n notifications in the last
    three days looked for a phone, and none reached one. The daily check words it for the admin;
    since AG3 (UX54-02) the person's own Home says it too, from this one rule.

    **Only what looked for a phone counts, and only against a phone that was there** (#429). One
    switched off, withdrawn, or too late to be worth sending was never tried, so it says nothing of
    the phone. Nor does anything from before their newest phone was registered: turning
    notifications on is believed at once, until something fails to arrive."""
    newest = await db.scalar(
        select(func.max(PushSubscription.created_at)).where(
            PushSubscription.user_id == person.id, PushSubscription.revoked_at_utc.is_(None)
        )
    )
    if newest is None:
        return ("noDevice", 0)
    tried = (
        await db.execute(
            select(Notification.status, Notification.created_at_utc).where(
                Notification.user_id == person.id,
                Notification.created_at_utc >= now - NOTIFICATION_WINDOW,
                or_(
                    Notification.status.in_(
                        (NotificationStatus.sent.value, NotificationStatus.failed.value)
                    ),
                    and_(
                        Notification.status == NotificationStatus.suppressed.value,
                        or_(
                            Notification.suppressed_reason.is_(None),
                            Notification.suppressed_reason == SUPPRESSED_NO_SUBSCRIPTIONS,
                        ),
                    ),
                ),
            )
        )
    ).all()
    if any(status == NotificationStatus.sent.value for status, _ in tried):
        return None
    if not any(written >= newest for _, written in tried):
        return None
    return ("undelivered", len(tried))


async def why_not_at_once(
    db: AsyncSession, person: Profile, category: NotificationCategory, now: datetime
) -> WhyNotTold | None:
    """Why a push of this kind would not reach this person as it happened, or None when it would.
    By the same rules as `notifications.queue_notification`, asked before there is one to send."""
    trouble = await notification_trouble(db, person, now)
    if trouble is not None:
        return "noPhone" if trouble[0] == "noDevice" else "cannotReach"
    preference = await get_or_create_preferences(db, person.id)
    if switched_off(preference, category):
        return "switchedOff"
    _, held = scheduled_delivery(preference, now)
    return _HELD.get(held or "")
