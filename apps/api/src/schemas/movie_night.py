"""Wire models for movie night — Batch 35, §8.3 and §8.4."""

from __future__ import annotations

import uuid
from typing import Any, Literal

from pydantic import BaseModel, Field

from src.schemas.told import Told
from src.schemas.wire import UtcDatetime, UtcDatetimeIn


class SuggestionRequest(BaseModel):
    """Put a film forward. **Exactly one of `movieId` and `tmdbId`.**"""

    movieId: uuid.UUID | None = None
    tmdbId: int | None = None
    #: Required with `tmdbId`, ignored with `movieId` — a film in the collection reads its
    #: own metadata, and one outside it has none to read.
    title: str | None = Field(default=None, max_length=500)
    year: int | None = None
    posterPath: str | None = None
    overview: str | None = None


class SessionCopyRequest(BaseModel):
    """When the new night is for, null for tonight, and which of the old night's films come."""

    plannedStart: UtcDatetimeIn | None = None
    #: Cards on the old night's list; omitted for all of them, empty for none (#477).
    films: list[uuid.UUID] | None = Field(default=None, max_length=1000)


class CopyFilm(BaseModel):
    """A film that can come with a copy of a night."""

    id: uuid.UUID
    title: str
    year: int | None
    posterPath: str | None


class CopyFilmList(BaseModel):
    items: list[CopyFilm]


class SessionCreateRequest(BaseModel):
    """§8.3's "session creation with filters", in Batch 12's smart-collection shape.

    AE10 (#355): the filters are ``underTwoHours``, ``inNeitherDiary`` and ``fourK``
    (booleans) and ``genre`` (a TMDB genre name), in place of the year box; ``userIds`` are
    who is watching, sent the night as it starts. Omitted, nobody is sent it, as before.
    """

    filters: dict[str, Any] = Field(default_factory=dict)
    plannedStart: UtcDatetimeIn | None = None
    userIds: list[uuid.UUID] = Field(default_factory=list)


class PersonResponse(BaseModel):
    id: uuid.UUID
    displayName: str


class ParticipantResponse(PersonResponse):
    #: Batch T4 — whether this person was asked: a notification was written for them, which is
    #: not the same as one reaching them (``told``).
    invited: bool = False
    #: AL3 (#422): what became of asking them, until they have opened the night. Null for
    #: whoever started it, for somebody who came by the link, and once a night has ended. Once a
    #: film is settled on (AL4), what became of telling somebody who is in about that; null for
    #: whoever settled on it.
    told: Told | None = None
    lastSeen: UtcDatetime | None = None
    cantMakeIt: bool = False


class SendRequest(BaseModel):
    """Batch T4, snag 11 — who to send tonight to.

    AJ2 (#411): always named, at least one. It used to mean everyone when omitted, which in a
    two-person app was "the other person"; with more people a night goes only to those ticked.
    """

    userIds: list[uuid.UUID] = Field(min_length=1)


class CopyPlaceResponse(BaseModel):
    location: str | None = None
    section: str | None = None
    shelf: str | None = None


class MatchResponse(BaseModel):
    #: AL4 (#422): its card on the night's list, which is what is settled on.
    suggestionId: uuid.UUID
    #: Null when the match is a film nobody owns, which Batch S7 made possible.
    movieId: uuid.UUID | None = None
    title: str
    year: int | None = None
    posterPath: str | None = None
    #: AE10 (#355), proposal D: how long it runs and where each copy is, so the match says
    #: which shelf to go to; empty for a film nobody owns.
    runtimeMinutes: int | None = None
    places: list[CopyPlaceResponse] = Field(default_factory=list)
    #: When it was first logged as watched; null until it has been.
    loggedAt: UtcDatetime | None = None


class SettledResponse(BaseModel):
    """The film "Watch this tonight" settled on (AL4, #422)."""

    film: MatchResponse
    at: UtcDatetime
    #: Whose tap it was; null once their account has gone.
    by: PersonResponse | None = None


class MovieNightSessionResponse(BaseModel):
    """One sitting.

    `inviteToken` is returned **only to people already in the session**. It is the whole
    credential for joining — the same reasoning as Batch 27's gift slug — so an endpoint
    that leaked it would be an open door with extra steps.
    """

    id: uuid.UUID
    status: Literal["open", "ended"]
    filters: dict[str, Any]
    inviteToken: str
    invitePath: str
    participantCount: int = Field(ge=1)
    #: Batch T4. Who is in tonight, and who could still be sent it (empty once it ends).
    people: list[ParticipantResponse] = Field(default_factory=list)
    invitable: list[PersonResponse] = Field(default_factory=list)
    plannedStart: UtcDatetime | None = None
    createdAt: UtcDatetime
    endedAt: UtcDatetime | None = None
    startedById: uuid.UUID
    #: Batch X12a: the film at the head of the night: the one settled on, or the latest everyone
    #: who is in agrees on. Null while there is neither, and, on an open night, for a reader who
    #: is not in and so has a say to come (AL4, #422).
    match: MatchResponse | None = None
    settled: SettledResponse | None = None


class MovieNightSessionListResponse(BaseModel):
    items: list[MovieNightSessionResponse]
    total: int = Field(ge=0)
    #: AE10 (#355), proposal A: who a new night can be sent to as it starts — everyone who
    #: can sign in, except the caller.
    people: list[PersonResponse] = Field(default_factory=list)


class CantMakeItRequest(BaseModel):
    cantMakeIt: bool


class SettleRequest(BaseModel):
    """ "Watch this" on a film from the list, or, with null, "Choose another film" (AT2)."""

    filmId: uuid.UUID | None


class MoveRequest(BaseModel):
    """A new time for a night, or a first one for a night that had none (AL5, #422)."""

    plannedStart: UtcDatetimeIn
