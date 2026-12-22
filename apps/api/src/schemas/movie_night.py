"""Wire models for movie night — Batch 35, §8.3 and §8.4."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field

from src.schemas.told import Told, WhyNotTold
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


class SessionCreateRequest(BaseModel):
    """§8.3's "session creation with filters", in Batch 12's smart-collection shape.

    AE10 (#355): the filters are ``underTwoHours``, ``inNeitherDiary`` and ``fourK``
    (booleans) and ``genre`` (a TMDB genre name), in place of the year box; ``userIds`` are
    who is watching, sent the night as it starts. Omitted, nobody is sent it, as before.
    AL5 (#422): ``film`` is the first idea, and the starter's pick, on a night started from a
    film's own page.
    """

    filters: dict[str, Any] = Field(default_factory=dict)
    plannedStart: UtcDatetimeIn | None = None
    userIds: list[uuid.UUID] = Field(default_factory=list)
    film: SuggestionRequest | None = None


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
    #: AE10 (#355), proposal C: how many films this person has added, never which, and
    #: whether they have the night open now ("choosing now": seen in the last five minutes).
    added: int = Field(default=0, ge=0)
    lastSeen: UtcDatetime | None = None
    choosingNow: bool = False
    #: AL4 (#422): whether a match needs them: they started the night, opened it or picked, and
    #: have not said they can't make it.
    isIn: bool = False
    #: When they finished picking, if they have: a film put forward since is one they have not
    #: seen.
    doneAt: UtcDatetime | None = None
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


class OwnViewingResponse(BaseModel):
    """The reader's own viewing of a night's film, for their stars (AL5, #422)."""

    id: uuid.UUID
    rating: float | None = Field(default=None, ge=0.5, le=5)


class WatchChoice(BaseModel):
    """A film a night nobody settled asks about, the morning after (AO1, #434)."""

    suggestionId: uuid.UUID
    #: Null for a film nobody owns.
    movieId: uuid.UUID | None = None
    title: str
    posterPath: str | None = None


class WatchedResponse(BaseModel):
    """The day after a settled night: whether they watched it (AL5, #422). Since AO1 (#434), of a
    night nobody settled too: which film it was, if any."""

    #: The evening it was for, in London.
    day: date
    #: Whether it is still the reader's to say, and whether only for themselves: nobody else was
    #: in, or somebody has already answered for themselves alone.
    asked: bool
    justYou: bool = False
    #: Whether the reader watched it: as they said, or somebody answering for everyone did, or as
    #: their diary has it. Null while nobody has said, and for somebody who was not in.
    you: bool | None = None
    #: Whether the reader can take that answer back.
    canUndo: bool = False
    #: Who watched it, in the order they joined.
    by: list[PersonResponse] = Field(default_factory=list)
    #: Only on the night's own page, and only once the reader has watched it.
    viewing: OwnViewingResponse | None = None
    #: AO1 (#434), a night nobody settled: the films to say which of, the night's only match alone
    #: or else the films everyone picked or the most picked. Empty once a film is said.
    choices: list[WatchChoice] = Field(default_factory=list)
    #: Whether the film is the night's only match, taken as its film by rule (#407).
    byRule: bool = False


class ClosestFilmResponse(BaseModel):
    """A film that came closest, and who picked it (AL4, #422)."""

    film: MatchResponse
    pickedBy: list[PersonResponse]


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
    #: AL4 (#422): every film everyone who is in has picked, the latest first. Only on the
    #: night's own page, and only for a reader who is in.
    matches: list[MatchResponse] = Field(default_factory=list)
    #: The films that came closest, and who picked them, **only once everyone who is in has
    #: finished with nothing agreed**. Null until then: nobody's picks are told while anyone is
    #: choosing (#186). Empty when nobody picked anything.
    closest: list[ClosestFilmResponse] | None = None
    settled: SettledResponse | None = None
    #: The titles of films this reader picked and was told were a match, which no longer are.
    lapsed: list[str] = Field(default_factory=list)
    #: Only to somebody who has finished picking, on the night's own page: why word of a match would
    #: not reach their phone as it happens (#429). Null when it would.
    notToldBecause: WhyNotTold | None = None
    #: AL5 (#422): from six the morning after the film settled on was for, whether they watched it.
    #: Null before that, and on a night that settled on nothing.
    watched: WatchedResponse | None = None


class MovieNightSessionListResponse(BaseModel):
    items: list[MovieNightSessionResponse]
    total: int = Field(ge=0)
    #: AE10 (#355), proposal A: who a new night can be sent to as it starts — everyone who
    #: can sign in, except the caller.
    people: list[PersonResponse] = Field(default_factory=list)


class WatchedByResponse(BaseModel):
    """One other participant who has seen this film, and when — Batch S7.

    `DECISIONS.md` #157's fourth point. **Everyone except the person asking**: "have I
    seen it" is on the film's own page; what a card needs to say is whether the people you
    are choosing with have.
    """

    personName: str
    watchedAt: str


class PersonFilmResponse(BaseModel):
    personId: uuid.UUID
    personName: str
    lastWatchedAt: date | None = None
    personalRating: float | None = Field(default=None, ge=0.5, le=5)


class CandidateResponse(BaseModel):
    """A film on tonight's list.

    **Batch S7 made this a suggestion rather than a deal from the deck.** `movieId` is null
    for a film outside the Archive — those can be suggested now, and carry their own title
    and poster because there is no `movies` row to read them from.
    """

    suggestionId: uuid.UUID
    movieId: uuid.UUID | None = None
    tmdbId: int | None = None
    title: str
    year: int | None = None
    posterPath: str | None = None
    overview: str | None = None
    runtimeMinutes: int | None = None
    genres: list[str] = Field(default_factory=list)
    #: Top billing, for the "what is this" question a card has to answer before a swipe.
    cast: list[str] = Field(default_factory=list)
    #: Who put it forward. Null for the films the session was seeded with — nobody
    #: suggested those.
    suggestedBy: str | None = None
    #: AL2 (#422): and who that is, so the list can say "Your idea" to the person whose it is.
    suggestedById: uuid.UUID | None = None
    suggestedAt: UtcDatetime | None = None
    #: Where it can be streamed, for a film nobody owns. #157: `get_watch_providers`
    #: already exists, so the streaming half needed no new integration.
    streamingOn: list[str] = Field(default_factory=list)
    #: Which *other* participants have seen it, and when.
    watchedBy: list[WatchedByResponse] = Field(default_factory=list)
    #: This person's own swipe, if they have made one. The deck no longer hides what you
    #: have voted on, because a shortlist everyone is adding to is a list you re-read.
    myVote: bool | None = None
    people: list[PersonFilmResponse] = Field(default_factory=list)
    locations: list[CopyPlaceResponse] = Field(default_factory=list)
    imdbId: str | None = None
    imdbRating: float | None = Field(default=None, ge=0, le=10)
    imdbVotes: int | None = Field(default=None, ge=0)
    imdbCheckedAt: UtcDatetime | None = None
    streamingLink: str | None = None
    #: AE10 (#355), proposal B: why a film the night dealt is on it, read now: someone in the
    #: night rated it 4½ or 5, or it is in nobody's diary. Null for a film somebody put
    #: forward, and for one dealt before AE10 that is neither any more.
    dealtAs: Literal["worthARewatch", "inNeitherDiary"] | None = None


class CandidateListResponse(BaseModel):
    items: list[CandidateResponse]
    total: int = Field(ge=0)
    #: AL2 (#422): the card of the film just added, for the page to show where it went. It may
    #: have been somebody's idea already. Null when the list is only read.
    addedId: uuid.UUID | None = None


class DoneRequest(BaseModel):
    """ "I'm done", or "Pick more" (AL4, #422)."""

    done: bool
    #: Somebody who opened the night and went quiet, for a person who has finished to stop
    #: waiting for. Omitted, it is about the caller.
    userId: uuid.UUID | None = None


class CantMakeItRequest(BaseModel):
    cantMakeIt: bool


class SettleRequest(BaseModel):
    """ "Watch this tonight", or, with null, "Choose another film" (AL4, #422)."""

    suggestionId: uuid.UUID | None


class MoveRequest(BaseModel):
    """A new time for a night, or a first one for a night that had none (AL5, #422)."""

    plannedStart: UtcDatetimeIn


class WatchedRequest(BaseModel):
    """ "Did you watch it?", answered (AL5, #422). Null takes back the answer the caller gave."""

    watched: bool | None = True
    #: For everyone who was in and has not said, or for the caller alone.
    everyone: bool = True
    #: AO1 (#434): for a night nobody settled, which of its films was watched.
    suggestionId: uuid.UUID | None = None


class VoteRequest(BaseModel):
    suggestionId: uuid.UUID
    liked: bool


class VoteResponse(BaseModel):
    """The result of one swipe.

    `match` is non-null only on the swipe that *completes* one, so the browser can show it
    immediately without waiting for the event stream to come back round.
    """

    recorded: bool
    match: MatchResponse | None = None
