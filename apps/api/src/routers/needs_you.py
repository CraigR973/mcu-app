"""Home's "Needs you" row: what the person signed in can act on now — Batch AC1 (#335).

**Derived from the loan rows on every read, never stored.** A disc confirmed shelved leaves
everyone's row at once, and no job has to keep a list true between runs. AC5 adds cinema trip
replies to the same row.

**Shared by the people who keep the shelves** (AE8, #355, superseding the per-person list of
#336 and the private reviews of #351 for them): each keeper sees every keeper's items, their own
first, each with its owner, so the web can say "You" or the other's name. Only the owner can act
on an item, except the shelf jobs both keepers already do. Another keeper's cinema trip item
shows only on a trip the reader is on, as trips are their members' alone (#345). Anyone else
still sees only their own. Nobody is pushed about another person's item: this is a read.

**Mark puts every disc back** (AF1, #372, superseding #363 for putting a disc back): a disc
back but not shelved is his item, whoever borrowed it and whoever recorded it back, so Craig
reads "Mark to put back …" after his own items. Loans still lets either keeper confirm it
shelved. Handing a disc over and chasing an overdue loan keep #363's rule.

**Who sees what** (#335):

- A disc back but not shelved, and a disc asked for and waiting to be handed over, go to the
  people who keep the shelves. Whoever asked is waiting rather than acting, so their own
  request is not theirs to hand over.
- A loan past its due date, or out 14 days or more with none, goes to its borrower and to the
  people who keep the shelves.
- Anyone else, such as a later onboarded person who neither keeps the shelves nor borrowed
  the disc, sees nothing of it.

Only each copy's current loan counts, as on Loans: returned history never makes a task. The
row only reads; every action is Loans' own, so there is no second write path.

Since AC2 the same read carries the reader's next planned screening, so Home's top slot is one
request. Since AL3 (#422) it carries the movie nights they were asked to and the one they have in
progress (`services/movie_night/home.py`),
which are only ever the reader's own.
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import CurrentUser
from src.clock import utc_today, utcnow
from src.models.movie_night import MovieNightSession
from src.models.profile import Profile
from src.routers.movies import Database
from src.schemas.needs_you import (
    NeedsYouResponse,
    NeedsYouTripItem,
    NextScreening,
    WatchlistAdded,
)
from src.services.assigned_reviews import list_reviews
from src.services.audiences import keeps_the_shelves, shelf_keepers
from src.services.cinema_trips import trips
from src.services.movie_list import OnList, films_on
from src.services.movie_night.home import (
    night_in_progress,
    night_invites,
    night_match,
    not_opened,
    open_nights,
    others_on,
)
from src.services.needs_you import needs_you_items, owner
from src.services.watchlists import not_opened as watchlists_not_opened

router = APIRouter(prefix="/api/v1", tags=["needs-you"])


async def next_screening(db: AsyncSession, person: Profile, now: datetime) -> NextScreening | None:
    """The soonest open night ``person`` is in with a planned start still ahead (AC2). One they
    were asked to and have not opened is an invitation instead (AL3), so it is not here twice."""
    session = await db.scalar(
        open_nights(person, now)
        .where(MovieNightSession.planned_start_utc > now, ~not_opened(person))
        .order_by(MovieNightSession.planned_start_utc, MovieNightSession.id)
        .limit(1)
    )
    if session is None or session.planned_start_utc is None:
        return None
    return NextScreening(
        sessionId=session.id,
        plannedStart=session.planned_start_utc,
        withNames=await others_on(db, session.id, person),
        matchTitle=await night_match(db, session),
        settled=session.settled_suggestion_id is not None,
    )


async def shared_trips(
    db: AsyncSession, person: Profile, keepers: list[Profile], now: datetime
) -> list[NeedsYouTripItem]:
    """The reader's own trip items, then, for a shelf keeper, the other keepers' on trips the
    reader is on (AE8): an invitation waiting for Mark's reply shows to Craig who proposed it."""
    items = [
        item.model_copy(update={"owner": owner(person)})
        for item in await trips.needs_you_trips(db, person, now)
    ]
    if not keeps_the_shelves(person):
        return items
    on = await trips.trip_ids_of(db, person)
    for other in keepers:
        if other.id == person.id:
            continue
        items += [
            item.model_copy(update={"owner": owner(other)})
            for item in await trips.needs_you_trips(db, other, now, to_another=True)
            if item.tripId in on
        ]
    return items


@router.get("/needs-you", response_model=NeedsYouResponse)
async def needs_you(user: CurrentUser, db: Database) -> NeedsYouResponse:
    """What the person signed in can act on now, and their next screening. For a shelf keeper,
    every keeper's items, each with its owner, their own first (AE8, #355)."""
    now = utcnow()
    keepers = await shelf_keepers(db)
    shared = [k.id for k in keepers] if keeps_the_shelves(user) else []
    return NeedsYouResponse(
        reviews=[
            review
            for review in await list_reviews(db, user, shared_with=shared)
            # AH2 (#401): a closed question is nobody's move either.
            if review.status not in ("resolved", "closed")
        ],
        items=await needs_you_items(db, user, today=utc_today(), keepers=keepers),
        nextScreening=await next_screening(db, user, now),
        trips=await shared_trips(db, user, keepers, now),
        nextTrip=await trips.next_trip(db, user, now),
        nightInvites=await night_invites(db, user, now),
        nightInProgress=await night_in_progress(db, user, now),
        watchlistsAdded=[
            WatchlistAdded(
                watchlistId=added.watchlist.id,
                name=added.watchlist.name,
                withNames=added.with_names,
                films=len(await films_on(db, OnList(watchlist_id=added.watchlist.id))),
            )
            for added in await watchlists_not_opened(db, user)
        ],
    )
