"""AS1 (CR56-01, DS57-02): the 08:00 job carries on, and someone outside it notices.

**What this proves:**

- **Each person in the daily push is guarded.** One of three people's read raises, as a Python
  error or as a database error that would leave the transaction unusable; the other two are
  pushed, the failure is counted, and the overdue-loan reminder queued before it survives.
- **Each daily check is guarded.** The assistant key check raises; the checks after it (the
  cinemas, the shops, TMDB's age) still run and are recorded, and the failure is a row of its
  own naming the check and the exception's type, never its text, pushed to the admin once. A
  check that raised leaves its earlier rows as they were, and its own row clears when it runs.
- **The push and the check are named guarded steps of the 08:00 job.** Either step raising as a
  whole leaves the rest of the morning running, and the heartbeat counts what failed: the step,
  each person skipped and each check that raised. Inside a savepoint, so the job's own queued
  rows are kept.
- **A watcher outside the job.** The eBay job pushes the admin once when the 08:00 job's beat,
  or the daily check's last run, is older than 26 hours: an aged beat pushes once, a fresh one
  does not, a second run does not push again; it runs before eBay is asked, and its own failure
  never stops the eBay pass. The push goes through the faked push service only.

**What it does not:** Railway's cron firing, or a real phone getting the push.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from datetime import timedelta
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.clock import utc_today, utcnow
from src.models.health import HealthCheck, JobHeartbeat
from src.models.loan import Loan
from src.models.notification import Notification, NotificationCategory, PushSubscription
from src.models.profile import Profile, UserRole
from src.scripts import ebay_watch, run_reminders
from src.services import health_checks, heartbeat, reminders
from src.services.health_checks import CheckSummary, run_daily_check
from src.services.morning_watch import STALE_AFTER, watch_the_morning
from src.services.needs_you import OwnTask
from src.services.notifications import queue_notification
from src.services.reminders import ReminderSummary
from tests.conftest import quiet_hours_not_now
from tests.test_movie_night_send import RecordingSender
from tests.test_needs_you_api import _disc

TODAY = utc_today()


@pytest_asyncio.fixture
async def db(db_conn: AsyncConnection) -> AsyncIterator[AsyncSession]:
    session = AsyncSession(
        bind=db_conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )
    # The checks and the watcher read whole tables; start the ones they judge from empty.
    for model in (JobHeartbeat, HealthCheck):
        await session.execute(delete(model))
    await session.flush()
    try:
        yield session
    finally:
        await session.close()


async def _person(db: AsyncSession, label: str, role: UserRole = UserRole.viewer) -> Profile:
    person = Profile(
        id=uuid.uuid4(),
        display_name=f"AS1 {label} {uuid.uuid4().hex[:6]}",
        role=role,
        pin_hash="test-pin-hash",
    )
    db.add(person)
    await db.flush()
    await quiet_hours_not_now(db, person.id)
    return person


async def _phone(db: AsyncSession, person: Profile) -> str:
    endpoint = f"https://push.example.com/{uuid.uuid4().hex}"
    db.add(
        PushSubscription(
            id=uuid.uuid4(), user_id=person.id, endpoint=endpoint, p256dh="p" * 87, auth="a" * 22
        )
    )
    await db.flush()
    return endpoint


async def _notes(
    db: AsyncSession, person: Profile, category: NotificationCategory
) -> list[Notification]:
    return list(
        (
            await db.scalars(
                select(Notification).where(
                    Notification.user_id == person.id,
                    Notification.category == category.value,
                )
            )
        ).all()
    )


# ---------------------------------------------------------------------------
# Each person in the daily push
# ---------------------------------------------------------------------------


async def _raise_python(db: AsyncSession) -> None:
    raise RuntimeError("one person's read broke")


async def _raise_key(db: AsyncSession) -> None:
    raise KeyError("text that must never reach a row")


async def _raise_database(db: AsyncSession) -> None:
    # A real database error: without a savepoint, every query after it in the transaction fails.
    await db.execute(text("SELECT * FROM as1_no_such_table"))


@pytest.mark.parametrize("breaks", [_raise_python, _raise_database], ids=["python", "database"])
async def test_one_persons_failing_read_skips_them_alone(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch, breaks: Any
) -> None:
    """CR56-01: one of three people's read raises; the other two are pushed, the pass goes on."""
    keeper = await _person(db, "keeper")
    keeper.keeps_shelves = True
    first = await _person(db, "member one", UserRole.member)
    broken = await _person(db, "member two", UserRole.member)
    third = await _person(db, "member three", UserRole.member)
    # An overdue loan: its reminder is queued by a sender before the daily push.
    item = await _disc(db, "AS1 Overdue Film")
    db.add(
        Loan(
            id=uuid.uuid4(),
            collection_item_id=item.id,
            borrower_name="A friend",
            lent_date=TODAY - timedelta(days=20),
            due_date=TODAY - timedelta(days=3),
            state="out",
        )
    )
    await db.flush()
    ours = {first.id, broken.id, third.id}

    async def own_tasks(db: AsyncSession, person: Profile, **_: Any) -> list[OwnTask]:
        if person.id == broken.id:
            await breaks(db)
        if person.id in ours:
            return [OwnTask(kind="review", name="Check a film")]
        return []

    monkeypatch.setattr(reminders, "own_tasks", own_tasks)

    summary = await reminders.run_reminders(db, as_of=TODAY, seed_seasons=False)
    await db.flush()

    assert summary.needs_you_failed == 1
    assert summary.needs_you == 2
    assert len(await _notes(db, first, NotificationCategory.daily_reminder)) == 1
    assert len(await _notes(db, third, NotificationCategory.daily_reminder)) == 1
    assert await _notes(db, broken, NotificationCategory.daily_reminder) == []
    # The reminder queued before the failure is still there, and the session still works.
    assert summary.overdue_loans == 1
    assert len(await _notes(db, keeper, NotificationCategory.loans)) == 1


# ---------------------------------------------------------------------------
# Each daily check
# ---------------------------------------------------------------------------


def _with_broken_key_check(breaks: Any, called: list[str]) -> tuple[Any, ...]:
    """Every check, each recording that it ran; the assistant key check raising."""

    async def check_assistant_key(db: AsyncSession, now: Any) -> list[Any]:
        called.append("check_assistant_key")
        await breaks(db)
        return []

    def spy(check: Any) -> Any:
        async def run(db: AsyncSession, now: Any) -> Any:
            called.append(check.__name__)
            return await check(db, now)

        run.__name__ = check.__name__
        return run

    return tuple(
        check_assistant_key if check is health_checks.check_assistant_key else spy(check)
        for check in health_checks.CHECKS
    )


@pytest.mark.parametrize(
    ("breaks", "raised"),
    [(_raise_key, "KeyError"), (_raise_database, "ProgrammingError")],
    ids=["python", "database"],
)
async def test_a_raising_check_is_a_row_of_its_own_and_the_rest_run(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch, breaks: Any, raised: str
) -> None:
    """R3's hypothesis, proved by the synthesis: the key check raising stopped the checks after
    it. Now the cinemas, shops and TMDB checks still run and are recorded."""
    admin = await _person(db, "admin", UserRole.admin)
    called: list[str] = []
    monkeypatch.setattr(health_checks, "CHECKS", _with_broken_key_check(breaks, called))
    now = utcnow().replace(microsecond=0)

    summary = await run_daily_check(db, now=now)

    after = called[called.index("check_assistant_key") + 1 :]
    assert after == ["check_cinemas", "check_shops", "check_tmdb_age"]
    assert summary.failed == ["assistant_key"]
    row = await db.get(HealthCheck, "check:failed:assistant_key")
    assert row is not None and not row.ok
    assert row.message == (
        f"The daily check could not run its assistant key check ({raised}); the other checks ran."
    )
    for key in ("cinema:job", "tmdb:age"):
        recorded = await db.get(HealthCheck, key)
        assert recorded is not None and recorded.checked_utc == now
    # Pushed to the admin, naming the check and the exception's type, never its words.
    (pushed,) = [
        note
        for note in await _notes(db, admin, NotificationCategory.attention)
        if "assistant key" in note.body
    ]
    assert raised in pushed.body
    assert "never reach" not in pushed.body and "as1_no_such_table" not in pushed.body


async def test_a_raising_check_keeps_its_old_rows_and_its_own_row_clears(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A check that could not say is not a check that cleared: its rows stay as they were."""
    person = await _person(db, "member", UserRole.member)
    now = utcnow().replace(microsecond=0)
    await run_daily_check(db, now=now - timedelta(days=1))
    phone = await db.get(HealthCheck, f"person:{person.id}:notifications")
    assert phone is not None and not phone.ok  # no device

    async def check_people(db: AsyncSession, now: Any) -> list[Any]:
        raise RuntimeError("people broke")

    every = health_checks.CHECKS
    monkeypatch.setattr(
        health_checks,
        "CHECKS",
        tuple(check_people if c is health_checks.check_people else c for c in every),
    )
    summary = await run_daily_check(db, now=now)
    assert summary.failed == ["people"]
    await db.refresh(phone)
    assert not phone.ok and phone.failing_since_utc == now - timedelta(days=1)

    # The check runs again: its failure row clears, its own rows are judged as usual.
    monkeypatch.setattr(health_checks, "CHECKS", every)
    later = await run_daily_check(db, now=now + timedelta(days=1))
    assert later.failed == []
    failed_row = await db.get(HealthCheck, "check:failed:people")
    assert failed_row is not None and failed_row.ok and failed_row.message is None


# ---------------------------------------------------------------------------
# The push and the check as named guarded steps of the 08:00 job
# ---------------------------------------------------------------------------


async def test_a_guarded_step_rolls_back_alone_and_keeps_what_came_before(
    db: AsyncSession,
) -> None:
    """The step's savepoint: a database error in it leaves the reminders queued before it."""
    keeper = await _person(db, "keeper")
    queued = await queue_notification(
        db,
        user_id=keeper.id,
        category=NotificationCategory.loans,
        title="A film is overdue",
        body="",
        dedupe_key=f"as1-test:{keeper.id}",
    )
    assert queued is not None
    failed: list[str] = []

    async def step() -> None:
        await _raise_database(db)

    assert await run_reminders._step_in(db, "daily push", step, "fallback", failed) == "fallback"
    assert failed == ["daily push"]
    await db.commit()
    assert len(await _notes(db, keeper, NotificationCategory.loans)) == 1


class _Savepoint:
    async def __aenter__(self) -> _Savepoint:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None


class _Session:
    async def __aenter__(self) -> _Session:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def commit(self) -> None:
        return None

    def begin_nested(self) -> _Savepoint:
        return _Savepoint()


class _Sender:
    async def __aenter__(self) -> _Sender:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None


def _morning(monkeypatch: pytest.MonkeyPatch, **steps: Any) -> tuple[list[str], list[Any]]:
    """The 08:00 job with every outside step faked; returns what ran and each heartbeat."""
    events: list[str] = []
    beats: list[Any] = []

    async def beat(db: Any, job: str, outcome: str, **kwargs: Any) -> None:
        events.append("heartbeat")
        beats.append((job, outcome, kwargs.get("failures"), kwargs.get("detail")))

    def recorded(name: str, result: Any) -> Any:
        async def run(*args: Any, **kwargs: Any) -> Any:
            events.append(name)
            if name in steps:
                return await steps[name](*args, **kwargs)
            return result

        return run

    engine = SimpleNamespace(dispose=AsyncMock())
    monkeypatch.setattr(run_reminders, "create_async_engine", lambda *args: engine)
    monkeypatch.setattr(run_reminders, "AsyncSession", lambda *args, **kwargs: _Session())
    monkeypatch.setattr(run_reminders, "push_sender", lambda: _Sender())
    monkeypatch.setattr(run_reminders.heartbeat, "beat", beat)
    monkeypatch.setattr(
        run_reminders, "run_reminders", recorded("run_reminders", ReminderSummary())
    )
    monkeypatch.setattr(run_reminders, "notify_needs_you", recorded("notify_needs_you", None))
    monkeypatch.setattr(
        run_reminders, "run_daily_check", recorded("run_daily_check", CheckSummary())
    )
    monkeypatch.setattr(run_reminders, "sync_due", recorded("sync_due", []))
    monkeypatch.setattr(
        run_reminders, "deliver_pending", recorded("deliver", SimpleNamespace(sent=0, failed=0))
    )
    monkeypatch.setattr(run_reminders, "refresh_due", recorded("refresh_due", {"status": "ok"}))
    monkeypatch.setattr(run_reminders, "run_cinema_check", recorded("cinema", CheckSummary()))
    monkeypatch.setattr(run_reminders, "deliver_cinema_digest", recorded("digest", None))
    monkeypatch.setattr(run_reminders, "_refresh_tmdb", recorded("tmdb", None))
    return events, beats


async def _breaks(*args: Any, **kwargs: Any) -> Any:
    raise RuntimeError("the step broke")


@pytest.mark.parametrize(
    ("broken", "printed"),
    [("notify_needs_you", "daily push"), ("run_daily_check", "daily check")],
)
async def test_the_morning_carries_on_when_the_push_or_the_check_fails_as_a_whole(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], broken: str, printed: str
) -> None:
    """Before AS1 these ran unguarded, before the first commit: one raise stopped the morning."""
    events, beats = _morning(monkeypatch, **{broken: _breaks})

    assert await run_reminders._run(as_of=None, deliver=True) == 0

    assert events == [
        "run_reminders",
        "notify_needs_you",
        "run_daily_check",
        "sync_due",
        "deliver",
        "heartbeat",
        "refresh_due",
        "cinema",
        "digest",
        "tmdb",
    ]
    assert f"{printed}: failed, RuntimeError: the step broke" in capsys.readouterr().err
    job, outcome, failures, detail = beats[-1]
    assert (job, outcome, failures) == ("cron-reminders", "ran, 1 failed", 1)
    assert detail["failedSteps"] == [printed]


async def test_each_person_skipped_and_each_check_that_raised_is_on_the_beat(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The heartbeat counts the failures inside the steps, for the next daily check to name."""

    async def push(*args: Any, summary: ReminderSummary, **kwargs: Any) -> None:
        summary.needs_you = 2
        summary.needs_you_failed = 1

    async def check(*args: Any, **kwargs: Any) -> CheckSummary:
        return CheckSummary(checked=20, problems=1, new=[], failed=["assistant_key"])

    _events, beats = _morning(monkeypatch, notify_needs_you=push, run_daily_check=check)

    assert await run_reminders._run(as_of=None, deliver=True) == 0

    job, outcome, failures, detail = beats[-1]
    assert (job, outcome, failures) == ("cron-reminders", "ran, 2 failed", 2)
    assert detail["failedSteps"] == []
    assert detail["needsYouFailed"] == 1
    assert detail["checksFailed"] == ["assistant_key"]


# ---------------------------------------------------------------------------
# The watcher outside the job
# ---------------------------------------------------------------------------


async def _beats(db: AsyncSession, *, job_age: timedelta | None, check_age: timedelta | None):
    now = utcnow().replace(microsecond=0)
    if job_age is not None:
        await heartbeat.beat(db, heartbeat.REMINDERS, "ran", now=now - job_age)
    if check_age is not None:
        db.add(HealthCheck(check_key="ebay:listings", ok=True, checked_utc=now - check_age))
        # The cinema pass after the refresh is not the daily check: a fresh cinema row alone
        # does not make the check fresh.
        db.add(HealthCheck(check_key="cinema:job", ok=True, checked_utc=now))
        await db.flush()
    return now


async def test_an_aged_beat_pushes_the_admin_once_and_a_second_run_does_not(
    db: AsyncSession,
) -> None:
    admin = await _person(db, "admin", UserRole.admin)
    member = await _person(db, "member", UserRole.member)
    endpoint = await _phone(db, admin)
    await _phone(db, member)
    now = await _beats(db, job_age=timedelta(hours=27), check_age=timedelta(hours=27))
    sender = RecordingSender()

    first = await watch_the_morning(db, now=now, sender=sender)

    assert first.stale == ["cron-reminders", "daily-check"]
    # Every active admin is pushed; this one's phone got it.
    assert first.queued >= 1 and first.sent >= 1
    assert endpoint in sender.sent
    sent_first = list(sender.sent)
    (pushed,) = await _notes(db, admin, NotificationCategory.attention)
    assert pushed.status == "sent"
    assert pushed.body.startswith("The 08:00 job hasn't run since ")
    assert pushed.body.endswith("Check it in Railway.")
    assert await _notes(db, member, NotificationCategory.attention) == []

    # Two hours on, the job still silent: nothing new is written or sent.
    second = await watch_the_morning(db, now=now + timedelta(hours=2), sender=sender)
    assert (second.queued, second.sent) == (0, 0)
    assert sender.sent == sent_first
    assert len(await _notes(db, admin, NotificationCategory.attention)) == 1


async def test_a_fresh_beat_pushes_nobody(db: AsyncSession) -> None:
    admin = await _person(db, "admin", UserRole.admin)
    await _phone(db, admin)
    now = await _beats(db, job_age=timedelta(hours=2), check_age=timedelta(hours=2))
    sender = RecordingSender()

    result = await watch_the_morning(db, now=now, sender=sender)

    assert (result.stale, result.queued, sender.sent) == ([], 0, [])
    assert await _notes(db, admin, NotificationCategory.attention) == []


async def test_just_inside_26_hours_is_still_fresh(db: AsyncSession) -> None:
    admin = await _person(db, "admin", UserRole.admin)
    almost = STALE_AFTER - timedelta(minutes=5)
    now = await _beats(db, job_age=almost, check_age=almost)
    result = await watch_the_morning(db, now=now, sender=RecordingSender())
    assert result.stale == []
    assert await _notes(db, admin, NotificationCategory.attention) == []


async def test_a_daily_check_gone_quiet_while_the_job_beats_is_said_as_such(
    db: AsyncSession,
) -> None:
    admin = await _person(db, "admin", UserRole.admin)
    await _phone(db, admin)
    now = await _beats(db, job_age=timedelta(hours=1), check_age=timedelta(hours=30))

    result = await watch_the_morning(db, now=now, sender=RecordingSender())

    assert result.stale == ["daily-check"]
    (pushed,) = await _notes(db, admin, NotificationCategory.attention)
    assert pushed.body.startswith("The daily check hasn't run since ")
    assert "though the 08:00 job has" in pushed.body


async def test_a_job_that_never_beat_is_named(db: AsyncSession) -> None:
    admin = await _person(db, "admin", UserRole.admin)
    now = utcnow().replace(microsecond=0)
    result = await watch_the_morning(db, now=now, sender=RecordingSender())
    assert result.stale == ["cron-reminders", "daily-check"]
    (pushed,) = await _notes(db, admin, NotificationCategory.attention)
    assert pushed.body.startswith("The 08:00 job hasn't run yet")


async def test_the_ebay_job_watches_first_and_its_failure_never_stops_ebay(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    events: list[str] = []

    async def broken_watch(*args: Any, **kwargs: Any) -> Any:
        events.append("watch")
        raise RuntimeError("the watcher broke")

    class Unconfigured:
        configured = False

        async def __aenter__(self) -> Unconfigured:
            events.append("ebay")
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

    monkeypatch.setattr(ebay_watch, "AsyncSessionLocal", lambda: _Session())
    monkeypatch.setattr(ebay_watch, "push_sender", lambda: _Sender())
    monkeypatch.setattr(ebay_watch, "watch_the_morning", broken_watch)
    monkeypatch.setattr(ebay_watch, "EbayClient", Unconfigured)

    # eBay unconfigured exits 1 as before: the watcher ran first, failed, and changed nothing.
    assert await ebay_watch.main() == 1
    assert events == ["watch", "ebay"]
    assert "morning watch: failed, RuntimeError: the watcher broke" in capsys.readouterr().err
