"""Wire models for disc specs — Batch 23, §3.7."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from src.schemas.wire import UtcDatetime
from src.services.specs.bluray_com import is_release_url


class SpecsTargetRequest(BaseModel):
    """One disc and the release page it is described by."""

    collectionItemId: uuid.UUID
    sourceUrl: str = Field(min_length=1, max_length=500)

    @field_validator("sourceUrl")
    @classmethod
    def _within_bounds(cls, value: str) -> str:
        """`DECISIONS.md` #110's "exact release URLs only", enforced at the door.

        A 422 here rather than at fetch time means a mistyped or pasted-search URL is
        refused before anything leaves the building, which is the point.
        """
        if not is_release_url(value):
            raise ValueError(
                "sourceUrl must be an exact Blu-ray.com release URL "
                "(https://www.blu-ray.com/movies/<Title>/<id>/). The site's search routes "
                "are not permitted — see DECISIONS.md #110."
            )
        return value


class SpecsFetchRequest(BaseModel):
    """A batch of targets. **Makes live requests to Blu-ray.com.**"""

    targets: list[SpecsTargetRequest] = Field(min_length=1, max_length=25)
    #: Re-fetch a disc that already has specs. Off by default: #110 says successful results
    #: are cached indefinitely rather than refreshed automatically.
    refresh: bool = False


class SpecsRunResponse(BaseModel):
    """What a run did. **Every URL fetched is listed** — the ledger requires that."""

    fetched: list[str] = Field(default_factory=list)
    updated: int = Field(ge=0)
    skipped: int = Field(ge=0)
    failed: list[dict[str, str]] = Field(default_factory=list)
    halted: bool
    haltReason: str | None = None


class SpecsStateResponse(BaseModel):
    """Whether the integration is running, and what it has done.

    `halted` is the state #110 makes sticky: a `403`, a `429` or an objection stops
    everything, and only an owner decision starts it again.
    """

    halted: bool
    haltedReason: str | None = None
    haltedAt: UtcDatetime | None = None
    lastFetchAt: UtcDatetime | None = None
    fetchCount: int = Field(ge=0)
    #: How many discs currently hold data derived from that site — the number that would be
    #: removed if the owner decided to remove it.
    discsWithSpecs: int = Field(ge=0)


# ---------------------------------------------------------------------------
# The backfill (Batch T7, `DECISIONS.md` #202)
# ---------------------------------------------------------------------------


class SpecCoverageResponse(BaseModel):
    """Where the ~1,250 Blu-ray and 4K discs stand."""

    discs: int = Field(ge=0)
    withSpecs: int = Field(ge=0)
    #: Chosen, and waiting for the nightly fetch.
    accepted: int = Field(ge=0)
    #: Waiting for Craig: several editions, no year, or the page failed its year check.
    needsYou: int = Field(ge=0)
    #: Searched, and no release page came back.
    noMatch: int = Field(ge=0)
    skipped: int = Field(ge=0)
    notSearched: int = Field(ge=0)


class SpecRunResponse(BaseModel):
    id: uuid.UUID
    trigger: Literal["job", "admin"]
    status: Literal["running", "finished", "budget_spent", "stopped", "halted", "abandoned"]
    startedAt: UtcDatetime
    finishedAt: UtcDatetime | None = None
    searchBudget: int = Field(ge=0)
    #: Brave requests sent, retries included. Each is billed.
    searches: int = Field(ge=0)
    searched: int = Field(ge=0)
    accepted: int = Field(ge=0)
    queued: int = Field(ge=0)
    noMatch: int = Field(ge=0)
    restored: int = Field(ge=0)
    fetchBudget: int = Field(ge=0)
    fetched: int = Field(ge=0)
    applied: int = Field(ge=0)
    sentBack: int = Field(ge=0)
    fetchFailed: int = Field(ge=0)
    lastError: str | None = None


class SpecBackfillResponse(BaseModel):
    searchConfigured: bool
    halted: bool
    haltedReason: str | None = None
    coverage: SpecCoverageResponse
    run: SpecRunResponse | None = None
    searchesThisMonth: int = Field(ge=0)
    monthlyCeiling: int = Field(ge=0)
    searchesPerRun: int = Field(ge=0)
    fetchesPerRun: int = Field(ge=0)


class SpecCandidateResponse(BaseModel):
    url: str
    #: The page title the search engine gave, which is what Craig chooses between.
    title: str
    country: str | None = None
    #: The special edition's own words, without its label's line or formats (AI2). ``None``
    #: for the standard release.
    edition: str | None = None
    #: Same film, same format, UK edition.
    matches: bool
    #: ``restored`` is the page the 10 Sep test used for this disc.
    origin: Literal["search", "restored"]
    #: No special edition (AI2).
    standard: bool
    #: The label whose line the page names, such as "Indicator" (AI2).
    label: str | None = None
    #: The release date in Blu-ray.com's description of the page (AI2).
    released: date | None = None
    #: "Blu-ray" or "4K Blu-ray".
    formatLabel: str | None = None
    #: A SteelBook or another box for the same disc (AI2).
    packaging: bool


class SpecQueueItemResponse(BaseModel):
    lookupId: uuid.UUID
    collectionItemId: uuid.UUID
    movieId: uuid.UUID
    filmTitle: str
    year: int | None = None
    formatCode: str
    location: str | None = None
    status: Literal["needs_you", "no_match"]
    note: str | None = None
    searchQuery: str | None = None
    candidates: list[SpecCandidateResponse]
    #: Where the copy is kept, as a query value ("Front|1st") and a heading (AI2).
    place: str
    placeLabel: str
    #: The page its shelf's tap would take: its one release that is not packaging (AI2).
    standardUrl: str | None = None


class SpecShelfResponse(BaseModel):
    place: str
    label: str
    discs: int = Field(ge=1)


class SpecQueueResponse(BaseModel):
    items: list[SpecQueueItemResponse]
    #: Discs waiting on every shelf.
    total: int = Field(ge=0)
    #: Every shelf with a disc waiting, in the collection's order (AI2).
    shelves: list[SpecShelfResponse]
    #: The shelf ``items`` are from: the one asked for, or the first. ``None`` when nothing waits.
    place: str | None = None


class SpecStandardPick(BaseModel):
    lookupId: uuid.UUID
    url: str = Field(min_length=1, max_length=500)


class SpecStandardRequest(BaseModel):
    """A shelf's tap (AI2): the discs listed, each with the page it was shown with."""

    picks: list[SpecStandardPick] = Field(min_length=1, max_length=100)


class SpecLeftResponse(BaseModel):
    lookupId: uuid.UUID
    reason: str


class SpecStandardResponse(BaseModel):
    """Its own shape, not a decision: some discs may be settled and others left."""

    accepted: list[uuid.UUID]
    left: list[SpecLeftResponse]


class SpecSkippedItemResponse(BaseModel):
    lookupId: uuid.UUID
    movieId: uuid.UUID
    filmTitle: str
    year: int | None = None
    formatCode: str
    place: str
    placeLabel: str
    note: str | None = None
    decidedAt: UtcDatetime | None = None


class SpecSkippedResponse(BaseModel):
    """Discs marked as having no UK page, shelf by shelf (AI2)."""

    items: list[SpecSkippedItemResponse]
    total: int = Field(ge=0)


class SpecAcceptRequest(BaseModel):
    """One of the offered pages, or a Blu-ray.com release address Craig pasted."""

    url: str = Field(min_length=1, max_length=500)

    @field_validator("url")
    @classmethod
    def _within_bounds(cls, value: str) -> str:
        if not is_release_url(value.strip()):
            raise ValueError(
                "url must be an exact Blu-ray.com release page, such as "
                "https://www.blu-ray.com/movies/Heat-Blu-ray/12345/ (DECISIONS.md #110)."
            )
        return value.strip()


class SpecDecisionResponse(BaseModel):
    lookupId: uuid.UUID
    status: Literal["needs_you", "no_match", "accepted", "done", "skipped"]
    acceptedUrl: str | None = None
    how: Literal["auto", "confirmed", "pasted", "restored"] | None = None


class SpecBackfillStartResponse(BaseModel):
    """What pressing "Run a batch now" did. Only ``started`` searches or fetches anything."""

    outcome: Literal["started", "running", "halted", "nothing_due"]
    run: SpecRunResponse | None = None
