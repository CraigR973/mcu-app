"""What each person can act on now: the rules behind Home's Needs you and its morning push.

**One set of rules, two readers** (AQ1, #444). ``GET /needs-you`` (`routers/needs_you.py`) shows
the row; the morning reminders job (`services/reminders.py`) pushes each person a summary of the
items that are their own. Both read the loan rules below, so a disc that leaves the row leaves
the push the same morning. Derived from the rows on every read, never stored (#335).

**Mark puts every disc back** (AF1, #372): a disc back but not shelved is his item, whoever
borrowed it, so Craig reads "Mark to put back …" on Home and is never pushed about it.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.collection_item import CollectionItem, owned_copy
from src.models.loan import Loan, loan_state
from src.models.movie import Movie
from src.models.profile import Profile
from src.schemas.needs_you import NeedsYouLoanItem, NeedsYouOwner
from src.services.assigned_reviews import list_reviews
from src.services.audiences import keeps_the_shelves, puts_discs_back
from src.services.cinema_trips import trips
from src.services.movie_night.home import night_invites

#: A loan with no due date joins the row once it has been out this long (#335).
OPEN_ENDED_AFTER = timedelta(days=14)

#: Someone waiting comes first, then a disc that should be home, then the shelving.
_ORDER: dict[str, int] = {"handOver": 0, "overdue": 1, "putBack": 2}


def owner(person: Profile) -> NeedsYouOwner:
    return NeedsYouOwner(profileId=person.id, name=person.display_name)


def _overdue_from(loan: Loan) -> date | None:
    """The first day an out loan belongs on the row: the day after it was due, or 14 days
    after it went out when it has no due date."""
    if loan.due_date is not None:
        return loan.due_date + timedelta(days=1)
    if loan.lent_date is not None:
        return loan.lent_date + OPEN_ENDED_AFTER
    return None


async def _current_loans(db: AsyncSession) -> list[tuple[Loan, CollectionItem, Movie]]:
    """Each copy's current loan, chosen in the order Loans and every transition use."""
    current = (
        select(Loan.id)
        .distinct(Loan.collection_item_id)
        .order_by(
            Loan.collection_item_id,
            Loan.returned_date.is_(None).desc(),
            Loan.updated_at.desc(),
            Loan.created_at.desc(),
            Loan.id.desc(),
        )
        .subquery()
    )
    rows = await db.execute(
        select(Loan, CollectionItem, Movie)
        .join(current, current.c.id == Loan.id)
        .join(CollectionItem, CollectionItem.id == Loan.collection_item_id)
        .join(Movie, Movie.id == CollectionItem.movie_id)
        # A binned, sold or donated copy has no shelf to go back to and nobody to chase.
        .where(owned_copy(), Movie.deleted_at.is_(None))
    )
    return [(loan, item, movie) for loan, item, movie in rows.all()]


async def needs_you_items(
    db: AsyncSession, person: Profile, *, today: date, keepers: list[Profile] | None = None
) -> list[NeedsYouLoanItem]:
    """What ``person`` can act on now, and, for a shelf keeper, what the other keepers can
    (AE8): their own first, then most pressing first."""
    # A shelf's words are the Collection page's own; imported here, as a router's helper.
    from src.routers.movies import location_label

    keeper = keeps_the_shelves(person)
    reader = owner(person)
    others = [k for k in keepers or [] if k.id != person.id] if keeper else []
    # AF1 (#372): whoever puts discs back. With no such keeper active, each keeper's own.
    shelver = puts_discs_back(keepers or [])
    found: list[tuple[tuple[bool, int, date, str], NeedsYouLoanItem]] = []
    for loan, item, movie in await _current_loans(db):
        state = loan_state(loan)
        yours = loan.borrower_profile_id is not None and loan.borrower_profile_id == person.id
        kind: Literal["putBack", "handOver", "overdue"]
        whose = reader
        if state == "back" and keeper:
            kind, since = "putBack", loan.returned_date or today
            if shelver is not None:
                whose = owner(shelver)
        elif state == "asked_for" and keeper and not yours:
            kind, since = "handOver", loan.needed_by_date or today
        elif state == "asked_for" and keeper and others:
            # AE8: a keeper who asked sees their request too, as the other keeper's to hand over.
            kind, since, whose = "handOver", loan.needed_by_date or today, owner(others[0])
        elif state == "out" and (keeper or yours):
            overdue_from = _overdue_from(loan)
            if overdue_from is None or overdue_from > today:
                continue
            kind, since = "overdue", overdue_from
            # The other keeper's to give back when they borrowed it; otherwise a shelf job,
            # chasing whoever has it, and so the reader's own.
            borrower = next((k for k in others if k.id == loan.borrower_profile_id), None)
            if borrower is not None:
                whose = owner(borrower)
        else:
            continue
        found.append(
            (
                (whose.profileId != person.id, _ORDER[kind], since, movie.title.casefold()),
                NeedsYouLoanItem(
                    kind=kind,
                    loanId=loan.id,
                    movieId=movie.id,
                    movieTitle=movie.title,
                    posterPath=movie.poster_path,
                    locationLabel=location_label(item.section, item.shelf),
                    borrowerName=loan.borrower_name,
                    borrowerIsYou=yours,
                    lentDate=loan.lent_date,
                    returnedDate=loan.returned_date,
                    neededBy=loan.needed_by_date,
                    dueDate=loan.due_date,
                    daysOverdue=(
                        (today - loan.due_date).days
                        if kind == "overdue" and loan.due_date is not None
                        else None
                    ),
                    # Never negative, even for a legacy row lent "tomorrow" somewhere east.
                    daysOut=(
                        max(0, (today - loan.lent_date).days)
                        if kind == "overdue" and loan.lent_date is not None
                        else None
                    ),
                    owner=whose,
                ),
            )
        )
    return [entry for _, entry in sorted(found, key=lambda pair: pair[0])]


#: The kinds of item the morning push counts, in the order it names them (AQ1, #444): someone
#: waiting first, as on Home, then the shelving, then questions and invitations.
TaskKind = Literal[
    "handOver",
    "overdue",
    "putBack",
    "review",
    "tripInvite",
    "tripSuggestion",
    "tripWithdrawn",
    "nightInvite",
]

#: Each kind in plain words, one and several, for the push's title.
TASK_WORDS: dict[str, tuple[str, str]] = {
    "handOver": ("disc to hand over", "discs to hand over"),
    "overdue": ("overdue loan to chase", "overdue loans to chase"),
    "putBack": ("disc to put back", "discs to put back"),
    "review": ("question to answer", "questions to answer"),
    "tripInvite": ("cinema invitation to answer", "cinema invitations to answer"),
    "tripSuggestion": ("cinema trip suggestion to look at", "cinema trip suggestions to look at"),
    "tripWithdrawn": ("cinema trip to check", "cinema trips to check"),
    "nightInvite": ("movie night invitation to answer", "movie night invitations to answer"),
}


@dataclass(frozen=True)
class OwnTask:
    """One thing only this person can do now, for the morning push."""

    kind: TaskKind
    #: What the push's body calls it: a film, a question's title, whose movie night.
    name: str


async def own_tasks(
    db: AsyncSession,
    person: Profile,
    *,
    today: date,
    now: datetime,
    keepers: list[Profile],
) -> list[OwnTask]:
    """The items in ``person``'s Needs you that are theirs to act on (AQ1, #444, choice 1).

    **Their own only.** A shelf keeper's row shows the other keepers' items too (AE8); those are
    read here and dropped, so nobody is pushed about another person's item. **Tasks only:** "Did
    you watch it?", the next screening, the next trip and a night in progress are information,
    not tasks, and are never read. A review question counts while it is open: an answered one
    is the admin's move ("You answered · waiting for the admin"), and a changed one is Craig's.
    """
    tasks = [
        OwnTask(kind=item.kind, name=item.movieTitle)
        for item in await needs_you_items(db, person, today=today, keepers=keepers)
        if item.owner is not None and item.owner.profileId == person.id
    ]
    tasks += [
        OwnTask(kind="review", name=review.title)
        for review in await list_reviews(db, person, shared_with=[])
        if review.assignedTo == person.id and review.status == "open"
    ]
    tasks += [
        OwnTask(kind=item.kind, name=item.filmTitle)
        for item in await trips.needs_you_trips(db, person, now)
    ]
    tasks += [
        OwnTask(kind="nightInvite", name=f"{invite.fromName}'s movie night")
        for invite in await night_invites(db, person, now)
    ]
    order = list(TASK_WORDS)
    return sorted(tasks, key=lambda task: order.index(task.kind))


def daily_wording(tasks: list[OwnTask]) -> tuple[str, str]:
    """The push's title and body (AQ1): "4 discs to put back" when every item is one kind,
    "3 things need you" otherwise; the body names up to three, then "and 2 more"."""
    kinds = {task.kind for task in tasks}
    count = len(tasks)
    if len(kinds) == 1:
        one, several = TASK_WORDS[next(iter(kinds))]
        title = f"{count} {one if count == 1 else several}"
    else:
        title = f"{count} things need you"
    names = list(dict.fromkeys(task.name for task in tasks))
    shown, rest = names[:3], len(names) - 3
    if rest > 0:
        body = f"{', '.join(shown)} and {rest} more"
    elif len(shown) == 1:
        body = shown[0]
    else:
        body = f"{', '.join(shown[:-1])} and {shown[-1]}"
    return title, body
