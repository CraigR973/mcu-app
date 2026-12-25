"""The scheduled pass that turns dated facts into notifications.

Three senders live here, and between them they close two debts this batch inherited:
Batch 15 shipped §12.5's lending tracker without its "overdue triggers a push" clause, and
Batch 9 dropped the onboarding wizard's notifications step, both because push did not
exist (`DECISIONS.md` #50). It does now. Since AC5 the pass also queues each cinema trip's
morning-of reminder (`services.cinema_trips.trips.remind_today`, #345 decision 2), and since AL5
each planned movie night's (`services.movie_night.reminding.remind_planned`, #422). Since AQ1
(#444) it sends each person one morning summary of the tasks in their own Needs you.

**Everything is driven by an ``as_of`` date the caller supplies.** That is Batch 37's
pattern and it is what makes §5.11's acceptance — *"test date set 2 weeks before a seeded
event triggers a reminder"* — a test rather than a fortnight of waiting. It also keeps
gotcha 26 at bay: the date arrives from :func:`src.clock.utc_today`, never from
``date.today()``.

**Each sender marks its source row before returning**, so a pass that runs twice on the
same day sends nothing the second time. The notification's own ``dedupe_key`` is the
second belt: it carries the recipient's id as well as the source row's, because the key is
unique across the whole table and two people are told about the same sale.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utc_today, utcnow
from src.models.collection_item import CollectionItem
from src.models.loan import Loan
from src.models.movie import Movie
from src.models.notification import NotificationCategory
from src.models.profile import Profile
from src.models.release_calendar import (
    DISC_RELEASE_TYPES,
    RELEASE_TYPE_LABELS,
    ReleaseCalendarEntry,
)
from src.services.audiences import full_access_people, overdue_audience, shelf_keepers
from src.services.cinema_trips.trips import remind_today, remind_unbooked
from src.services.ebay_watch.catalogue import NOTHING_WANTED, nothing_wanted
from src.services.movie_night.reminding import remind_planned
from src.services.needs_you import daily_wording, own_tasks
from src.services.notifications import queue_notification
from src.services.sale_seasons import SALE_EVENT_TYPE, seed_year

logger = structlog.get_logger(__name__)

#: §5.11's "pre-sale push notifications", and the number its acceptance names.
SALE_LEAD_DAYS = 14
#: A week's warning on a disc coming out — long enough to pre-order, short enough that the
#: reminder is still about something imminent.
RELEASE_LEAD_DAYS = 7


@dataclass
class ReminderSummary:
    """What one pass did, by sender. Returned to the admin endpoint and asserted on."""

    as_of: date = field(default_factory=utc_today)
    sale_events: int = 0
    releases: int = 0
    overdue_loans: int = 0
    #: AC5 (#345, decision 2): trips whose showing is today, reminded on its morning.
    cinema_trips: int = 0
    #: AL5 (#422): movie nights planned for today, reminded on its morning.
    movie_nights: int = 0
    #: AN1 (#430): trips tomorrow that nobody going has said they have tickets for.
    unbooked_trips: int = 0
    seasons_seeded: int = 0
    #: AQ1 (#444): people with a task of their own in Needs you, each sent one summary.
    needs_you: int = 0
    #: AS1 (CR56-01): people whose summary could not be read; each was skipped, the rest pushed.
    needs_you_failed: int = 0
    #: Notifications actually written. Lower than the sum above when a category is off,
    #: because a suppressed notification is still a row but a deduplicated one is not.
    queued: int = 0


async def notify_upcoming_sales(
    db: AsyncSession, *, as_of: date, now: datetime, summary: ReminderSummary
) -> None:
    """§5.11 — tell the people with full access about a sale season inside the lead window.

    ``notified`` is checked and then set, so an event announces itself once however often
    this runs. The window is "between today and today + 14 days" rather than "exactly 14
    days away", because a pass that does not run for three days must still catch what it
    missed rather than skipping it silently.
    """
    horizon = as_of + timedelta(days=SALE_LEAD_DAYS)
    entries = list(
        (
            await db.execute(
                select(ReleaseCalendarEntry)
                .where(
                    ReleaseCalendarEntry.release_type == SALE_EVENT_TYPE,
                    ReleaseCalendarEntry.notified.is_(False),
                    ReleaseCalendarEntry.release_date >= as_of,
                    ReleaseCalendarEntry.release_date <= horizon,
                )
                .order_by(ReleaseCalendarEntry.release_date.asc())
            )
        )
        .scalars()
        .all()
    )
    if not entries:
        return

    # AJ2 (#411): a sale season is money, so full access only.
    people = await full_access_people(db)
    # AS3 (UX62-03): with Wanted empty (since 24 Nov) the push sent two people to an empty
    # list on 12 Dec. It now says so and opens Deals, where the shops' sales are.
    empty = await nothing_wanted(db)
    advice = (
        f"{NOTHING_WANTED} Deals shows what the shops have on sale."
        if empty
        else "Now is a good time to check your wanted list."
    )
    for entry in entries:
        days_away = (entry.release_date - as_of).days
        when = "today" if days_away == 0 else f"in {days_away} day{'s' if days_away > 1 else ''}"
        for person in people:
            written = await queue_notification(
                db,
                user_id=person.id,
                category=NotificationCategory.sale_events,
                title=f"{entry.title} starts {when}",
                body=f"{entry.title} is on {entry.release_date:%A %-d %B}. {advice}",
                url="/deals" if empty else "/wanted",
                dedupe_key=f"sale-event:{entry.id}:{person.id}",
                now=now,
            )
            if written is not None:
                summary.queued += 1
        entry.notified = True
        summary.sale_events += 1


async def notify_upcoming_releases(
    db: AsyncSession, *, as_of: date, now: datetime, summary: ReminderSummary
) -> None:
    """A 4K or Blu-ray about to go on sale: a week's warning, one push per disc.

    **Discs only.** Cinema dates are on the calendar to be looked at, not pushed. This rule
    used to cover every entry except a sale, and was harmless while the calendar was nearly
    empty. Batch T5 filled it with six months of cinema dates, and the first real run, at
    08:04 UTC on 24 Sep, sent Craig 27 pushes, 23 of them for films in cinemas
    (`DECISIONS.md` #210).
    """
    horizon = as_of + timedelta(days=RELEASE_LEAD_DAYS)
    entries = list(
        (
            await db.execute(
                select(ReleaseCalendarEntry)
                .where(
                    ReleaseCalendarEntry.release_type.in_(DISC_RELEASE_TYPES),
                    ReleaseCalendarEntry.notified.is_(False),
                    ReleaseCalendarEntry.release_date >= as_of,
                    ReleaseCalendarEntry.release_date <= horizon,
                )
                .order_by(ReleaseCalendarEntry.release_date.asc())
            )
        )
        .scalars()
        .all()
    )
    if not entries:
        return

    # AJ2 (#411): a disc about to go on sale is a price to come, so full access only.
    people = await full_access_people(db)
    for entry in entries:
        kind = RELEASE_TYPE_LABELS.get(entry.release_type, entry.release_type)
        for person in people:
            written = await queue_notification(
                db,
                user_id=person.id,
                category=NotificationCategory.releases,
                title=f"{entry.title} — {kind}",
                body=f"Out on {entry.release_date:%A %-d %B}.",
                url="/calendar",
                dedupe_key=f"release:{entry.id}:{person.id}",
                now=now,
            )
            if written is not None:
                summary.queued += 1
        entry.notified = True
        summary.releases += 1


async def notify_overdue_loans(
    db: AsyncSession, *, as_of: date, now: datetime, summary: ReminderSummary
) -> None:
    """§12.5's missing half — *"overdue loan triggers a push"*.

    **The people who keep the shelves and the borrower, each in their own words** (AJ2, #411;
    both people since Batch W3, `DECISIONS.md` #249). The borrower, when they use the app,
    reads "You've had …"; the others read the borrower's name. A member who neither keeps the
    shelves nor borrowed it hears nothing. ``loans.reminder_sent`` is the
    column Batch 15 left for exactly this, and it still makes the reminder a one-off.
    """
    rows = list(
        (
            await db.execute(
                select(Loan, CollectionItem, Movie)
                .join(CollectionItem, CollectionItem.id == Loan.collection_item_id)
                .join(Movie, Movie.id == CollectionItem.movie_id)
                .where(
                    Loan.returned_date.is_(None),
                    (Loan.state.is_(None) | (Loan.state == "out")),
                    Loan.lent_date.is_not(None),
                    Loan.reminder_sent.is_(False),
                    Loan.due_date.is_not(None),
                    Loan.due_date < as_of,
                )
                .order_by(Loan.due_date.asc())
            )
        ).all()
    )
    if not rows:
        return

    for loan, _item, movie in rows:
        assert loan.due_date is not None  # guaranteed by the query's `is_not(None)`
        assert loan.lent_date is not None
        overdue_days = (as_of - loan.due_date).days
        # AJ2 (#411): the people who keep the shelves and the borrower, nobody else.
        for person in await overdue_audience(db, loan.borrower_profile_id):
            who = "You've" if loan.borrower_profile_id == person.id else f"{loan.borrower_name} has"
            written = await queue_notification(
                db,
                user_id=person.id,
                category=NotificationCategory.loans,
                title=f"{movie.title} is overdue",
                body=(
                    f"{who} had it since {loan.lent_date:%-d %B}; "
                    f"it was due back {overdue_days} day{'s' if overdue_days != 1 else ''} ago."
                ),
                url="/loans",
                dedupe_key=f"loan-overdue:{loan.id}:{person.id}",
                now=now,
            )
            if written is not None:
                summary.queued += 1
        loan.reminder_sent = True
        summary.overdue_loans += 1


async def notify_needs_you(
    db: AsyncSession, *, as_of: date, now: datetime, summary: ReminderSummary
) -> None:
    """AQ1 (#444): one push each morning to every active person with a task of their own.

    The owner's three choices: **real tasks only** (`services.needs_you.own_tasks`, never "Did
    you watch it?" or another person's item); **a switch**, ``daily_reminder``, on by default,
    which ``queue_notification`` applies with quiet hours, digest mode and pausing; and **nobody
    skipped for having opened the app today**. One push per person per day: the dedupe key is
    the person and the day, so a second run sends nothing twice. The one-off pushes (an overdue
    loan, a trip, a movie night) are untouched; this is a summary of what is still waiting.

    **Each person is guarded** (AS1, CR56-01): one person's read reaches four services (loans,
    questions, trips, nights), and before AS1 its exception escaped the pass and stopped the
    whole 08:00 job. Each person now runs inside a savepoint: a failure rolls back that person's
    work alone, is logged with the exception's type, is counted in
    ``summary.needs_you_failed`` (which the job's heartbeat carries), and the next person is
    pushed. A savepoint, not a bare ``try``, because a database error leaves the transaction
    unusable until it is rolled back, and the overdue-loan reminders queued earlier in the same
    session must survive it.
    """
    keepers = await shelf_keepers(db)
    people = (
        await db.scalars(
            select(Profile)
            .where(Profile.is_active.is_(True), Profile.deleted_at.is_(None))
            .order_by(Profile.display_name, Profile.id)
        )
    ).all()
    for person in people:
        person_id = person.id
        try:
            async with db.begin_nested():
                written = await _push_needs_you(db, person, as_of=as_of, now=now, keepers=keepers)
        except Exception as exc:  # noqa: BLE001 - one person's failure never stops the rest
            logger.warning(
                "needs_you_person_failed",
                profile_id=str(person_id),
                error=type(exc).__name__,
                exc_info=True,
            )
            summary.needs_you_failed += 1
            continue
        if written is None:
            continue
        summary.needs_you += 1
        if written:
            summary.queued += 1


async def _push_needs_you(
    db: AsyncSession,
    person: Profile,
    *,
    as_of: date,
    now: datetime,
    keepers: list[Profile],
) -> bool | None:
    """One person's morning summary: ``None`` with nothing to do, else whether a row was written."""
    tasks = await own_tasks(db, person, today=as_of, now=now, keepers=keepers)
    if not tasks:
        return None
    title, body = daily_wording(tasks)
    written = await queue_notification(
        db,
        user_id=person.id,
        category=NotificationCategory.daily_reminder,
        title=title,
        body=body,
        url="/",
        dedupe_key=f"needs-you-daily:{person.id}:{as_of.isoformat()}",
        now=now,
    )
    return written is not None


async def run_reminders(
    db: AsyncSession,
    *,
    as_of: date | None = None,
    now: datetime | None = None,
    seed_seasons: bool = True,
    daily_push: bool = True,
) -> ReminderSummary:
    """Run every sender for one day, and return what each of them did.

    ``daily_push=False`` leaves out the morning summary (AQ1): the 08:00 job runs it as a named
    guarded step of its own (AS1, CR56-01), after this, so a failure in it cannot roll back
    what the senders here queued.

    ``as_of`` and ``now`` are separate on purpose: the first is the calendar day the
    reminders are *about*, the second is the instant used for quiet hours and digest
    scheduling. A test that pretends it is a fortnight before Black Friday still wants
    "now" to be a real time of day.
    """
    as_of = as_of or utc_today()
    now = now or utcnow()
    summary = ReminderSummary(as_of=as_of)

    if seed_seasons:
        # This year and next, so a pass running in December still has January's dates.
        for year in (as_of.year, as_of.year + 1):
            summary.seasons_seeded += len(await seed_year(db, year))

    await notify_upcoming_sales(db, as_of=as_of, now=now, summary=summary)
    await notify_upcoming_releases(db, as_of=as_of, now=now, summary=summary)
    await notify_overdue_loans(db, as_of=as_of, now=now, summary=summary)
    # AC5: a trip's reminder is about the showing's own day, read from ``now`` rather than
    # ``as_of``: a catch-up for a missed day must not remind anyone of a film already shown.
    reminded, written = await remind_today(db, now)
    summary.cinema_trips += reminded
    summary.queued += written
    # AN1: the day before, if nobody going has said they have a ticket.
    reminded, written = await remind_unbooked(db, now)
    summary.unbooked_trips += reminded
    summary.queued += written
    # AL5: the same of a night at home, for the same reason.
    reminded, written = await remind_planned(db, now)
    summary.movie_nights += reminded
    summary.queued += written
    # AQ1: last, so it reads what the senders above left, and the morning's state of each row.
    if daily_push:
        await notify_needs_you(db, as_of=as_of, now=now, summary=summary)

    logger.info(
        "reminders_run",
        as_of=as_of.isoformat(),
        sale_events=summary.sale_events,
        releases=summary.releases,
        overdue_loans=summary.overdue_loans,
        cinema_trips=summary.cinema_trips,
        movie_nights=summary.movie_nights,
        unbooked_trips=summary.unbooked_trips,
        needs_you=summary.needs_you,
        needs_you_failed=summary.needs_you_failed,
        queued=summary.queued,
    )
    return summary
