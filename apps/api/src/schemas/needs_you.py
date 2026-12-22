"""Home's "Needs you" row — Batch AC1 (#335)."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from src.schemas.assigned_reviews import AssignedReviewResponse
from src.schemas.cinema_trips import ShowingFlag
from src.schemas.movie_night import WatchChoice
from src.schemas.told import Told
from src.schemas.wire import UtcDatetime

#: A count of whole days, never negative.
Days = Annotated[int, Field(ge=0)]


class NeedsYouOwner(BaseModel):
    """Whose item it is — AE8 (#355): the web says "You" on the reader's own, the other's name
    on theirs. Putting a disc back is Mark's (AF1, #372); the other shelf jobs both keepers can
    do are each keeper's own."""

    profileId: uuid.UUID
    name: str


class NeedsYouLoanItem(BaseModel):
    """One disc the reader can act on. The web words it; the API decides who sees it."""

    #: ``putBack``: back but not shelved. ``handOver``: asked for and waiting. ``overdue``:
    #: past its due date, or out 14 days or more with none.
    kind: Literal["putBack", "handOver", "overdue"]
    loanId: uuid.UUID
    movieId: uuid.UUID
    movieTitle: str
    posterPath: str | None
    #: The copy's home position, where "Put back" will shelve it unless changed.
    locationLabel: str
    #: Who has it, or who asked for it.
    borrowerName: str
    #: The reader is the borrower: "Give it back" rather than "Ask them for it".
    borrowerIsYou: bool
    lentDate: date | None
    returnedDate: date | None
    neededBy: date | None
    dueDate: date | None
    #: Days past the due date, on an overdue item that has one; null otherwise.
    daysOverdue: Days | None
    #: Days since it went out, on an overdue item; null otherwise.
    daysOut: Days | None
    #: AE8: whose item it is. The reader's own for a shelf job, chasing an overdue loan
    #: included; the other keeper's on a loan they borrowed or a request the reader made. AF1
    #: (#372): Mark's on every disc to put back.
    owner: NeedsYouOwner | None = None


class NextScreening(BaseModel):
    """The reader's next planned movie night, for the top of Home (AC2)."""

    sessionId: uuid.UUID
    plannedStart: UtcDatetime
    #: Everyone else in it, by name, in the order they joined.
    withNames: list[str]
    #: The film everyone who is in has picked, once they have, and whether it is settled on (AL4,
    #: #422).
    matchTitle: str | None = None
    settled: bool = False


class NeedsYouTripItem(BaseModel):
    """A cinema trip only the reader can act on (AC5, #345). The web words it."""

    #: ``tripInvite``: waiting for the reader's reply. ``tripSuggestion``: to the proposer, an
    #: invitee suggests another time. ``tripWithdrawn``: to the proposer, the cinema no longer
    #: lists the time as the trip has it.
    kind: Literal["tripInvite", "tripSuggestion", "tripWithdrawn"]
    tripId: uuid.UUID
    filmTitle: str
    posterPath: str | None
    venueName: str
    venueTimezone: str
    startsAtUtc: UtcDatetime
    proposerName: str
    #: Who suggests another time, on a ``tripSuggestion``.
    fromName: str | None = None
    #: Why, on a ``tripWithdrawn``: withdrawn (which includes gone, or moved to another time)
    #: or cancelled.
    flag: ShowingFlag | None = None
    #: AE8: whose item it is: the invitee's reply, or the proposer's to deal with. Another
    #: keeper's item shows only on a trip the reader is on, and only its owner can act on it.
    owner: NeedsYouOwner | None = None
    #: AL3 (#422): on another keeper's ``tripInvite``, whether they have been told of it.
    told: Told | None = None


class NextTrip(BaseModel):
    """The reader's next cinema trip they proposed or are going on (AC5, #345)."""

    tripId: uuid.UUID
    filmTitle: str
    venueName: str
    venueTimezone: str
    startsAtUtc: UtcDatetime
    #: Everyone else going, the proposer first.
    withNames: list[str]
    #: AN1 (#430): how many of the people going have said they have a ticket for this time, of
    #: how many are going (the proposer counted).
    ticketsBooked: int = Field(default=0, ge=0)
    peopleGoing: int = Field(default=1, ge=1)


class NightInvite(BaseModel):
    """An open movie night the reader was asked to and has not opened yet (AL3, #422). Only ever
    the reader's own."""

    sessionId: uuid.UUID
    #: Who asked them.
    fromName: str
    #: Everyone else on it, by name, in the order they joined.
    withNames: list[str]
    #: How many films there are to pick from, and the posters of the first three that have one.
    films: int = Field(ge=0)
    posters: list[str] = Field(default_factory=list, max_length=3)
    #: When it is planned for; null for one started for that day.
    plannedStart: UtcDatetime | None = None
    createdAt: UtcDatetime
    #: AL4 (#422): the film, once one is settled on: there is nothing left to pick.
    settledOn: str | None = None


class NightInProgress(BaseModel):
    """The newest open night the reader started or has opened, from its time on (AL3, #422), until
    they say they can't make it (AL4). One planned for later is ``nextScreening``'s."""

    sessionId: uuid.UUID
    withNames: list[str]
    films: int = Field(ge=0)
    #: How many of them the reader has picked.
    yourPicks: int = Field(ge=0)
    #: AL4 (#422): where it has got to. ``done``: the reader has finished picking and somebody
    #: else has not. ``match``: everyone who is in has picked ``matchTitle``, and ``settled``: it
    #: is the film. ``closest``: everyone has finished, with nothing agreed.
    state: Literal["choosing", "done", "match", "closest", "settled"] = "choosing"
    matchTitle: str | None = None
    plannedStart: UtcDatetime | None = None
    createdAt: UtcDatetime
    #: How many more of the reader's nights are in progress.
    others: int = Field(default=0, ge=0)


class DidYouWatch(BaseModel):
    """A settled night whose evening has gone, for the reader to say whether they watched the film
    (AL5, #422). Only ever the reader's own."""

    sessionId: uuid.UUID
    #: Null for a film nobody owns.
    movieId: uuid.UUID | None = None
    title: str
    posterPath: str | None = None
    #: The evening it was for, in London, and the time it was planned for, if it was.
    day: date
    plannedStart: UtcDatetime | None = None
    #: Everyone else who was in, by name, in the order they joined, and which of them watched it.
    withNames: list[str]
    watchedNames: list[str] = Field(default_factory=list)
    #: Whether the reader answers only for themselves: nobody else was in, or somebody has already
    #: answered for themselves alone.
    justYou: bool = False
    #: AO1 (#434), a night nobody settled: the films to say which of. ``title`` names them all.
    choices: list[WatchChoice] = Field(default_factory=list)


class TripDidYouWatch(BaseModel):
    """AN2 (#430): a cinema trip whose showing has gone, for the reader to say whether they watched
    the film, as a night's is asked (#427). Only ever the reader's own. The same words as a night's
    where they mean the same, so one row on Home can ask either."""

    tripId: uuid.UUID
    #: Null for a film the archive has no row for yet.
    movieId: uuid.UUID | None = None
    title: str
    posterPath: str | None = None
    #: The showing's date, by the cinema's own clock, and when it started.
    day: date
    plannedStart: UtcDatetime
    venueName: str
    #: Everyone else going, by name, and which of them watched it.
    withNames: list[str]
    watchedNames: list[str] = Field(default_factory=list)
    justYou: bool = False


class NeedsYouResponse(BaseModel):
    #: AE8 (#355): for the people who keep the shelves, every keeper's open reviews, the
    #: reader's own first; only the assignee can answer (``canAnswer``).
    reviews: list[AssignedReviewResponse] = Field(default_factory=list)
    #: The reader's own first, then most pressing first. Empty when there is nothing to do.
    items: list[NeedsYouLoanItem]
    #: AC2: the next screening the reader is in, planned and not ended; null when none. Home
    #: shows it beside "Needs you" from this one read, so it adds no request.
    nextScreening: NextScreening | None = None
    #: AC5: cinema trips the reader can act on, soonest showing first. A field of its own, not
    #: new kinds in ``items``, so a build installed before AC5 still reads this answer.
    trips: list[NeedsYouTripItem] = Field(default_factory=list)
    #: AC5: the reader's next trip, for Home's top slot when it is sooner than the screening.
    nextTrip: NextTrip | None = None
    #: AL3 (#422): movie nights the reader was asked to, until they open them: tonight's first,
    #: then the soonest planned.
    nightInvites: list[NightInvite] = Field(default_factory=list)
    nightInProgress: NightInProgress | None = None
    #: AL5 (#422): settled nights to say "Did you watch it?" of, the newest first: from the morning
    #: after, for a week, until the reader or somebody answering for everyone has said.
    didYouWatch: list[DidYouWatch] = Field(default_factory=list)
    #: AN2 (#430): trips to say "Did you watch it?" of, the latest showing first: from six the
    #: morning after, for a week, until the reader or somebody answering for everyone has said. A
    #: field of its own, so a build from before AN2 never takes a trip for a night.
    tripDidYouWatch: list[TripDidYouWatch] = Field(default_factory=list)
