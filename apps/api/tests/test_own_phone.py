"""#429: what the app says of somebody's own phone is true.

**What this proves:** somebody who turns notifications on is believed at once, whatever went
undelivered before, and until something fails to arrive; a push that was never tried (switched
off, too late to be worth sending, withdrawn) says nothing of the phone; the daily check reads the
same rule; and somebody who has finished picking films is promised word of a match only when a push
would reach them as it happened.

**What it does not:** a push arriving on a phone (`test_movie_night_send.py` says why).
"""

from __future__ import annotations

import os
import uuid
from datetime import datetime, time, timedelta

import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.notification import (
    SUPPRESSED_CATEGORY_DISABLED,
    SUPPRESSED_DEAL_ENDED,
    SUPPRESSED_NO_SUBSCRIPTIONS,
    SUPPRESSED_PAUSED,
    SUPPRESSED_TOO_LATE,
    SUPPRESSED_WITHDRAWN,
    Notification,
    NotificationCategory,
    PushSubscription,
)
from src.models.profile import Profile
from src.services import webpush
from src.services.health_checks import check_people
from src.services.notifications import (
    DeliveryOutcome,
    DeliveryResult,
    get_or_create_preferences,
    queue_notification,
)
from src.services.own_phone import why_not_at_once
from src.services.push_transport import set_push_sender
from tests.test_movie_night_ae10 import _night
from tests.test_movie_night_al2 import _read
from tests.test_movie_night_al3 import _start
from tests.test_movie_night_al4 import _cards, _finish, _pick, _settle
from tests.test_movie_night_send import RecordingSender, _as, _person, _phone
from tests.test_movie_night_send import _clear_overrides as _clear_overrides
from tests.test_movie_night_send import db as db
from tests.test_movie_night_send import pushes as pushes


class Unreachable:
    """A push service that takes nothing, and does not say the phone has gone."""

    async def send(self, subscription: PushSubscription, payload: bytes) -> DeliveryResult:
        return DeliveryResult(DeliveryOutcome.failed, 503, "unavailable")


async def _turn_on(db: AsyncSession, person: Profile) -> None:
    """What "Turn on" does: the browser registers itself."""
    key = webpush.vapid_public_key_bytes(ec.generate_private_key(ec.SECP256R1()))
    async with _as(db, person) as client:
        answer = await client.post(
            "/api/v1/notifications/subscriptions",
            json={
                "endpoint": f"https://push.example.com/{uuid.uuid4().hex}",
                "keys": {
                    "p256dh": webpush.b64url_encode(key),
                    "auth": webpush.b64url_encode(os.urandom(16)),
                },
                "deviceLabel": "iPhone",
            },
        )
    assert answer.status_code == 201, answer.text


async def _home_says(db: AsyncSession, person: Profile) -> str | None:
    async with _as(db, person) as client:
        answer = await client.get("/api/v1/attention/mine")
    assert answer.status_code == 200, answer.text
    return answer.json()["notifications"]  # type: ignore[no-any-return]


async def _check_says(db: AsyncSession, person: Profile) -> str | None:
    return dict(await check_people(db, utcnow()))[f"person:{person.id}:notifications"]


async def _wrote(
    db: AsyncSession,
    person: Profile,
    status: str,
    reason: str | None = None,
    *,
    ago: timedelta = timedelta(hours=5),
) -> None:
    """A push to this person, and what became of it."""
    arrived = status == "sent"
    db.add(
        Notification(
            id=uuid.uuid4(),
            user_id=person.id,
            category="movie_night",
            status=status,
            suppressed_reason=reason,
            title="It's a match",
            body="",
            created_at_utc=utcnow() - ago,
            sent_at_utc=utcnow() - ago if arrived else None,
            delivered_count=1 if arrived else 0,
        )
    )
    await db.flush()


async def _had_it(db: AsyncSession, person: Profile, since: timedelta) -> None:
    """A phone registered ``since`` ago."""
    endpoint = await _phone(db, person)
    await db.execute(
        update(PushSubscription)
        .where(PushSubscription.endpoint == endpoint)
        .values(created_at=utcnow() - since)
    )


# ---------------------------------------------------------------------------
# Whether their phone is getting notifications
# ---------------------------------------------------------------------------


async def test_turning_notifications_on_is_believed_at_once(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """Somebody asked to a night before they had a phone set up does what Home tells them to, and
    was then told for three days that nothing was arriving."""
    craig, sam = await _person(db, "Craig"), await _person(db, "Sam")
    await _start(db, craig, sam)
    assert await _home_says(db, sam) == "noDevice"

    await _turn_on(db, sam)

    assert await _home_says(db, sam) is None
    assert await _check_says(db, sam) is None


async def test_something_that_fails_to_arrive_afterwards_is_said(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """Being believed is not being forgotten about: the next one to fail brings the notice, and
    the daily check then counts every one of the three days."""
    craig, sam = await _person(db, "Craig"), await _person(db, "Sam")
    await _start(db, craig, sam)
    await _turn_on(db, sam)
    set_push_sender(Unreachable())

    await _start(db, craig, sam)

    assert await _home_says(db, sam) == "undelivered"
    said = await _check_says(db, sam)
    assert said is not None and said.startswith(f"None of {sam.display_name}'s 2 notifications")


async def test_one_that_arrived_settles_it_whichever_phone_it_reached(db: AsyncSession) -> None:
    sam = await _person(db, "Sam")
    await _wrote(db, sam, "sent", ago=timedelta(days=2))
    await _had_it(db, sam, timedelta(days=1))
    await _wrote(db, sam, "failed")

    assert await _home_says(db, sam) is None


async def test_a_new_phone_is_not_blamed_for_an_old_one(db: AsyncSession) -> None:
    sam = await _person(db, "Sam")
    await _had_it(db, sam, timedelta(days=30))
    await _wrote(db, sam, "failed")
    assert await _home_says(db, sam) == "undelivered"

    await _turn_on(db, sam)

    assert await _home_says(db, sam) is None


@pytest.mark.parametrize(
    "reason",
    [
        SUPPRESSED_TOO_LATE,
        SUPPRESSED_CATEGORY_DISABLED,
        SUPPRESSED_WITHDRAWN,
        SUPPRESSED_DEAL_ENDED,
        SUPPRESSED_PAUSED,
        "cinema_digest_coalesced",
        "cinema_filter_empty",
    ],
)
async def test_one_that_was_never_tried_says_nothing_of_the_phone(
    db: AsyncSession, reason: str
) -> None:
    sam = await _person(db, "Sam")
    await _had_it(db, sam, timedelta(days=30))
    await _wrote(db, sam, "suppressed", reason)

    assert await _home_says(db, sam) is None
    assert await _check_says(db, sam) is None

    # Beside one that did look for a phone and found none, it neither hides it nor adds to it.
    await _wrote(db, sam, "suppressed", SUPPRESSED_NO_SUBSCRIPTIONS)
    assert await _home_says(db, sam) == "undelivered"
    said = await _check_says(db, sam)
    assert said is not None and said.startswith(f"None of {sam.display_name}'s 1 notifications")


async def test_asked_in_their_quiet_hours_their_phone_is_not_said_to_be_broken(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """As it happens: asked late for tonight, when the push would wait until the evening is over."""
    sam = await _person(db, "Sam")
    await _had_it(db, sam, timedelta(days=30))
    preference = await get_or_create_preferences(db, sam.id)
    preference.quiet_hours_timezone = "UTC"
    preference.quiet_hours_start = (utcnow() - timedelta(hours=1)).time()
    preference.quiet_hours_end = (utcnow() + timedelta(hours=1)).time()
    await db.flush()

    written = await queue_notification(
        db,
        user_id=sam.id,
        category=NotificationCategory.movie_night,
        title="Craig wants a film for tonight",
        body="",
        deliver_by_utc=utcnow(),
    )

    assert written is not None and written.suppressed_reason == SUPPRESSED_TOO_LATE
    assert await _home_says(db, sam) is None


# ---------------------------------------------------------------------------
# Whether they would hear of something as it happened
# ---------------------------------------------------------------------------

NIGHTS = NotificationCategory.movie_night
#: 20:00 and 22:30 on 20 Dec, in London.
EVENING, LATE = datetime(2026, 12, 20, 20, 0), datetime(2026, 12, 20, 22, 30)


async def test_why_a_push_would_not_reach_them_as_it_happened(db: AsyncSession) -> None:
    sam = await _person(db, "Sam")
    preference = await get_or_create_preferences(db, sam.id)
    preference.quiet_hours_timezone = "Europe/London"
    preference.quiet_hours_start, preference.quiet_hours_end = time(22), time(7)
    await db.flush()
    assert await why_not_at_once(db, sam, NIGHTS, EVENING) == "noPhone"

    await _turn_on(db, sam)
    assert await why_not_at_once(db, sam, NIGHTS, EVENING) is None
    assert await why_not_at_once(db, sam, NIGHTS, LATE) == "quietHours"

    preference.digest_mode = True
    await db.flush()
    assert await why_not_at_once(db, sam, NIGHTS, EVENING) == "dailyRoundUp"

    # Off is off, whatever the hour; and only for the kind that is off.
    preference.movie_night_enabled = False
    await db.flush()
    assert await why_not_at_once(db, sam, NIGHTS, LATE) == "switchedOff"
    preference.digest_mode = False
    await db.flush()
    assert await why_not_at_once(db, sam, NotificationCategory.loans, EVENING) is None


async def test_a_phone_nothing_reaches_comes_before_any_setting(db: AsyncSession) -> None:
    sam = await _person(db, "Sam")
    await _had_it(db, sam, timedelta(days=30))
    await _wrote(db, sam, "failed")
    (await get_or_create_preferences(db, sam.id)).movie_night_enabled = False
    await db.flush()

    assert await why_not_at_once(db, sam, NIGHTS, utcnow()) == "cannotReach"


async def test_only_somebody_who_has_finished_is_told_whether_they_will_hear_of_a_match(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    await _had_it(db, craig, timedelta(days=30))
    night = await _night(db, craig, mark)
    (heat,) = await _cards(db, night, craig, "Heat")

    # Mark has no phone set up, which is his own business until he is waiting to hear.
    await _pick(db, mark, night, heat)
    assert (await _read(db, mark, night))["notToldBecause"] is None

    assert (await _finish(db, mark, night))["notToldBecause"] == "noPhone"
    assert (await _read(db, mark, night))["notToldBecause"] == "noPhone"
    # It is each reader's own, and never said of anybody else.
    assert (await _read(db, craig, night))["notToldBecause"] is None
    async with _as(db, mark) as client:
        listed = (await client.get("/api/v1/movie-night")).json()["items"]
    assert [item["notToldBecause"] for item in listed] == [None]

    await _turn_on(db, mark)
    assert (await _read(db, mark, night))["notToldBecause"] is None

    (await get_or_create_preferences(db, mark.id)).movie_night_enabled = False
    await db.flush()
    assert (await _read(db, mark, night))["notToldBecause"] == "switchedOff"

    # Settled, so there is no match left to hear of.
    await _pick(db, craig, night, heat)
    await _settle(db, craig, night, heat)
    assert (await _read(db, mark, night))["notToldBecause"] is None
