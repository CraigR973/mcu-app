"""AQ1 (#444): the morning push summing up each person's own Needs you.

**What this proves:** the push counts a person's own tasks and nobody else's (Mark's discs to put
back are his, never Craig's); each kind is counted, and "Did you watch it?", the next screening,
the next trip and a night in progress are never even read; nothing to do sends nothing; a paused
person is sent nothing; the switch off leaves a suppressed row saying why, and the loan push as it
was; a second run the same day writes nothing; and the title and body read as the owner approved.

**What it does not:** a phone showing it (`OWNER-ACTIONS.md`), or the 08:00 job on Railway. Trip
items and review statuses come from their own readers, which have their own tests
(`test_cinema_trips.py`, `test_assigned_reviews*.py`); here those readers are replaced by fixed
answers, so what is proved is which of their items count.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import timedelta
from types import SimpleNamespace
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utc_today, utcnow
from src.models.loan import Loan
from src.models.notification import (
    SUPPRESSED_CATEGORY_DISABLED,
    Notification,
    NotificationCategory,
)
from src.models.profile import Profile, UserRole
from src.services import needs_you as needs_you_service
from src.services.audiences import shelf_keepers
from src.services.needs_you import OwnTask, daily_wording, own_tasks
from src.services.notifications import get_or_create_preferences
from src.services.reminders import ReminderSummary, notify_needs_you, run_reminders
from tests.test_movie_night_al3 import _open, _start
from tests.test_movie_night_send import _as, _person
from tests.test_movie_night_send import _clear_overrides as _clear_overrides
from tests.test_movie_night_send import db as db
from tests.test_needs_you_api import _disc

TODAY = utc_today()


async def _house(db: AsyncSession) -> SimpleNamespace:
    """Craig (admin), Mark (keeps the shelves, puts discs back) and Pat (a member)."""
    craig = await _person(db, "AQ1 Craig")
    craig.role = UserRole.admin
    mark = await _person(db, "AQ1 Mark")
    mark.keeps_shelves = True
    pat = await _person(db, "AQ1 Pat")
    pat.role = UserRole.member
    await db.flush()
    return SimpleNamespace(craig=craig, mark=mark, pat=pat)


async def _loan(
    db: AsyncSession,
    title: str,
    *,
    state: str,
    borrower: Profile | None = None,
    returned_days_ago: int | None = None,
    due_in_days: int | None = None,
) -> Loan:
    item = await _disc(db, title)
    loan = Loan(
        id=uuid.uuid4(),
        collection_item_id=item.id,
        borrower_name=borrower.display_name if borrower else "Dave",
        borrower_profile_id=borrower.id if borrower else None,
        lent_date=None if state == "asked_for" else TODAY - timedelta(days=10),
        due_date=None if due_in_days is None else TODAY + timedelta(days=due_in_days),
        returned_date=(
            None if returned_days_ago is None else TODAY - timedelta(days=returned_days_ago)
        ),
        needed_by_date=TODAY + timedelta(days=2) if state == "asked_for" else None,
        state=state,
    )
    db.add(loan)
    await db.flush()
    return loan


async def _tasks(db: AsyncSession, person: Profile) -> list[OwnTask]:
    return await own_tasks(db, person, today=TODAY, now=utcnow(), keepers=await shelf_keepers(db))


async def _daily(db: AsyncSession, person: Profile) -> list[Notification]:
    return list(
        (
            await db.scalars(
                select(Notification).where(
                    Notification.user_id == person.id,
                    Notification.category == NotificationCategory.daily_reminder.value,
                )
            )
        ).all()
    )


async def _run(db: AsyncSession) -> ReminderSummary:
    summary = ReminderSummary(as_of=TODAY)
    await notify_needs_you(db, as_of=TODAY, now=utcnow(), summary=summary)
    return summary


def _kinds(tasks: Sequence[OwnTask]) -> list[str]:
    return [task.kind for task in tasks]


# ---------------------------------------------------------------------------
# What counts, and whose
# ---------------------------------------------------------------------------


async def test_mark_is_pushed_his_discs_to_put_back_and_craig_is_not(db: AsyncSession) -> None:
    house = await _house(db)
    for title in ("Halloween", "Once Upon a Time... in Hollywood", "Dune", "Dune: Part Two"):
        await _loan(db, title, state="back", borrower=house.pat, returned_days_ago=2)

    await _run(db)

    [push] = await _daily(db, house.mark)
    assert push.title == "4 discs to put back"
    # In Home's order: back the same day, so by title.
    assert push.body == "Dune, Dune: Part Two, Halloween and 1 more"
    assert push.url == "/"
    assert push.dedupe_key == f"needs-you-daily:{house.mark.id}:{TODAY.isoformat()}"
    assert push.status == "queued"
    # Craig's Home reads "Mark to put back …"; it is never Craig's push (AF1, #372).
    assert await _tasks(db, house.craig) == []
    assert await _daily(db, house.craig) == []
    # Pat borrowed them, but putting a disc back is not a borrower's job.
    assert await _daily(db, house.pat) == []


async def test_each_loan_kind_counts_for_the_person_it_belongs_to(db: AsyncSession) -> None:
    house = await _house(db)
    await _loan(db, "Heat", state="asked_for", borrower=house.pat)
    await _loan(db, "Thief", state="out", borrower=house.pat, due_in_days=-3)

    # A keeper hands over what somebody asked for, and chases what is overdue.
    assert _kinds(await _tasks(db, house.craig)) == ["handOver", "overdue"]
    assert _kinds(await _tasks(db, house.mark)) == ["handOver", "overdue"]
    # Pat asked and is waiting, so only the overdue disc in Pat's hands is Pat's.
    assert await _tasks(db, house.pat) == [OwnTask(kind="overdue", name="Thief")]

    await _run(db)
    [push] = await _daily(db, house.craig)
    assert (push.title, push.body) == ("2 things need you", "Heat and Thief")


async def test_another_keepers_overdue_disc_is_theirs_not_yours(db: AsyncSession) -> None:
    house = await _house(db)
    await _loan(db, "Collateral", state="out", borrower=house.mark, due_in_days=-2)

    assert await _tasks(db, house.mark) == [OwnTask(kind="overdue", name="Collateral")]
    # Craig's Home shows it as Mark's to give back (AE8); it is not Craig's task.
    assert await _tasks(db, house.craig) == []


async def test_a_question_counts_only_while_it_is_open_and_the_persons_own(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    house = await _house(db)
    statuses = ["open", "answered", "changed", "resolved", "closed"]
    reviews = [
        SimpleNamespace(assignedTo=house.mark.id, status=status, title=f"Check {status}")
        for status in statuses
    ] + [SimpleNamespace(assignedTo=house.craig.id, status="open", title="Craig's question")]
    asked: list[dict[str, Any]] = []

    async def fake_reviews(_db: AsyncSession, reader: Profile, **kwargs: Any) -> list[Any]:
        asked.append({"reader": reader.id, **kwargs})
        return reviews

    monkeypatch.setattr(needs_you_service, "list_reviews", fake_reviews)

    # Answered is the admin's move and changed is Craig's: neither is a task for Mark.
    assert await _tasks(db, house.mark) == [OwnTask(kind="review", name="Check open")]
    # The reader's own reviews only: no other keeper's are asked for.
    assert asked == [{"reader": house.mark.id, "shared_with": []}]


async def test_cinema_trip_items_count_each_with_its_film(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    house = await _house(db)
    items = [
        SimpleNamespace(kind="tripInvite", filmTitle="Nosferatu"),
        SimpleNamespace(kind="tripSuggestion", filmTitle="Wicked"),
        SimpleNamespace(kind="tripWithdrawn", filmTitle="Gladiator II"),
    ]
    calls: list[dict[str, Any]] = []

    async def fake_trips(_db: AsyncSession, person: Profile, _now: Any, **kwargs: Any) -> list:
        calls.append({"person": person.id, **kwargs})
        return items

    monkeypatch.setattr(needs_you_service.trips, "needs_you_trips", fake_trips)

    assert await _tasks(db, house.pat) == [
        OwnTask(kind="tripInvite", name="Nosferatu"),
        OwnTask(kind="tripSuggestion", name="Wicked"),
        OwnTask(kind="tripWithdrawn", name="Gladiator II"),
    ]
    # Their own trips, never read as another person's (``to_another``).
    assert calls == [{"person": house.pat.id}]


async def test_a_movie_night_invitation_counts_until_it_is_opened(db: AsyncSession) -> None:
    house = await _house(db)
    night = await _start(db, house.craig, house.mark)

    [task] = await _tasks(db, house.mark)
    assert task.kind == "nightInvite"
    assert task.name == f"{house.craig.display_name}'s movie night"
    # Craig started it: a night in progress is information, not a task.
    assert await _tasks(db, house.craig) == []

    await _open(db, house.mark, night["id"])
    assert await _tasks(db, house.mark) == []


async def test_did_you_watch_and_whats_next_are_never_read(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ "Did you watch it?" (both), the next screening, the next trip and a night in progress
    are not tasks (the owner's choice 1): the push never asks for them."""
    from src.routers import needs_you as needs_you_router
    from src.services.cinema_trips import diary, trips
    from src.services.movie_night import home

    def never(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("the daily push read something that is not a task")

    for module, name in (
        (home, "did_you_watch"),
        (home, "night_in_progress"),
        (diary, "did_you_watch"),
        (trips, "next_trip"),
        (needs_you_router, "next_screening"),
    ):
        monkeypatch.setattr(module, name, never)
    house = await _house(db)
    await _loan(db, "Ronin", state="back", returned_days_ago=1)

    summary = await _run(db)

    assert summary.needs_you >= 1
    [push] = await _daily(db, house.mark)
    assert push.title == "1 disc to put back"


# ---------------------------------------------------------------------------
# Who is sent it, and how often
# ---------------------------------------------------------------------------


async def test_nothing_to_do_sends_nothing(db: AsyncSession) -> None:
    house = await _house(db)

    await _run(db)

    for person in (house.craig, house.mark, house.pat):
        assert await _daily(db, person) == []


async def test_a_paused_person_is_sent_nothing(db: AsyncSession) -> None:
    house = await _house(db)
    await _loan(db, "Manhunter", state="out", borrower=house.pat, due_in_days=-5)
    house.pat.is_active = False
    await db.flush()

    await _run(db)

    assert await _daily(db, house.pat) == []
    # The keepers still chase it.
    assert len(await _daily(db, house.craig)) == 1


async def test_the_switch_off_suppresses_it_and_leaves_the_loan_push_alone(
    db: AsyncSession,
) -> None:
    house = await _house(db)
    loan = await _loan(db, "The Insider", state="out", borrower=house.pat, due_in_days=-4)
    preference = await get_or_create_preferences(db, house.pat.id)
    assert preference.daily_reminder_enabled is True  # on by default (choice 2)
    preference.daily_reminder_enabled = False
    await db.flush()

    await run_reminders(db, as_of=TODAY, now=utcnow(), seed_seasons=False)

    [push] = await _daily(db, house.pat)
    assert (push.status, push.suppressed_reason) == ("suppressed", SUPPRESSED_CATEGORY_DISABLED)
    overdue = await db.scalar(
        select(Notification).where(
            Notification.dedupe_key == f"loan-overdue:{loan.id}:{house.pat.id}"
        )
    )
    assert overdue is not None and overdue.status == "queued"


async def test_a_second_run_the_same_day_sends_nothing_new(db: AsyncSession) -> None:
    house = await _house(db)
    await _loan(db, "Miami Vice", state="back", returned_days_ago=1)

    first = await _run(db)
    second = await _run(db)

    assert first.queued >= 1
    assert second.queued == 0
    assert len(await _daily(db, house.mark)) == 1


async def test_the_preferences_answer_carries_the_switch_and_saves_it(db: AsyncSession) -> None:
    house = await _house(db)
    async with _as(db, house.pat) as client:
        read = await client.get("/api/v1/notifications/preferences")
        assert read.status_code == 200, read.text
        assert read.json()["dailyReminderEnabled"] is True
        assert "daily_reminder" in read.json()["receives"]
        saved = await client.put(
            "/api/v1/notifications/preferences", json={"dailyReminderEnabled": False}
        )
    assert saved.status_code == 200, saved.text
    assert saved.json()["dailyReminderEnabled"] is False
    assert (await get_or_create_preferences(db, house.pat.id)).daily_reminder_enabled is False


# ---------------------------------------------------------------------------
# The words
# ---------------------------------------------------------------------------


def _task(kind: Any, name: str) -> OwnTask:
    return OwnTask(kind=kind, name=name)


def test_one_kind_says_the_count_and_the_kind() -> None:
    assert daily_wording([_task("putBack", "Halloween")]) == ("1 disc to put back", "Halloween")
    assert daily_wording(
        [
            _task("putBack", "Halloween"),
            _task("putBack", "Dune"),
            _task("putBack", "Dune: Part Two"),
        ]
    ) == ("3 discs to put back", "Halloween, Dune and Dune: Part Two")
    assert daily_wording([_task("review", "Check Titanic"), _task("review", "Check Heat")]) == (
        "2 questions to answer",
        "Check Titanic and Check Heat",
    )


def test_several_kinds_say_things_need_you() -> None:
    assert daily_wording(
        [_task("handOver", "Heat"), _task("nightInvite", "Craig's movie night")]
    ) == (
        "2 things need you",
        "Heat and Craig's movie night",
    )


def test_more_than_three_names_three_and_counts_the_rest() -> None:
    tasks = [_task("overdue", name) for name in ("A", "B", "C", "D", "E")]
    assert daily_wording(tasks) == ("5 overdue loans to chase", "A, B, C and 2 more")


def test_a_name_twice_is_named_once() -> None:
    tasks = [_task("putBack", "Dune"), _task("putBack", "Dune")]
    assert daily_wording(tasks) == ("2 discs to put back", "Dune")
