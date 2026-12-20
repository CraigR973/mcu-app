"""Whether somebody has really been told — AL3 (#422, the review's finding 3).

"Sent to Mark" was said as soon as a notification had been written for him: also when it was
held for the morning, and when there was no phone to send it to. Cinema trips said "No reply
yet" of somebody who had never heard of it. This says what became of the notification, from the
row the outbox already keeps (`models/notification.py`). **Nothing new is stored.**

"Told" means a push service took it for at least one of their phones, which is as much as any
app can know.
"""

from __future__ import annotations

from datetime import datetime

from src.models.notification import (
    DEFERRED_DIGEST,
    SUPPRESSED_CATEGORY_DISABLED,
    SUPPRESSED_NO_SUBSCRIPTIONS,
    SUPPRESSED_TOO_LATE,
    Notification,
    NotificationStatus,
)
from src.schemas.told import Told, WhyNotTold

_WHY: dict[str, WhyNotTold] = {
    SUPPRESSED_NO_SUBSCRIPTIONS: "noPhone",
    SUPPRESSED_CATEGORY_DISABLED: "switchedOff",
}


def what_became_of(notification: Notification, now: datetime) -> Told:
    """Told, held, or not told and why."""
    if notification.status == NotificationStatus.sent.value:
        return Told(state="told", at=notification.sent_at_utc)
    if notification.status == NotificationStatus.queued.value:
        due = notification.deliver_after_utc
        if due is not None and due > now:
            round_up = notification.deferred_reason == DEFERRED_DIGEST
            return Told(state="held", at=due, why="dailyRoundUp" if round_up else "quietHours")
        # Due, and not gone: a send that fell over, or one the next pass picks up.
        return Told(state="notTold", why="waiting")
    if notification.suppressed_reason == SUPPRESSED_TOO_LATE:
        # AL4 (#422): worth nothing by the time it could have gone, so it was not held.
        round_up = notification.deferred_reason == DEFERRED_DIGEST
        return Told(state="notTold", why="dailyRoundUp" if round_up else "quietHours")
    return Told(state="notTold", why=_WHY.get(notification.suppressed_reason or "", "cannotReach"))
