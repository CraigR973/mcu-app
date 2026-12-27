"""Wire models for the deals feed — Batch 22, phases 5.9 and 5.10.

camelCase written directly, no envelope — `DECISIONS.md` #6. Money is a string, as
everywhere else here: a price must not round-trip through a float.
"""

from __future__ import annotations

import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from src.schemas.wire import UtcDatetime


class UsualSourceResponse(BaseModel):
    """One part of an eBay find's usual price (Batch V8): eBay's figure, or a shop's."""

    source: str
    price: str


class DealResponse(BaseModel):
    """One discounted disc.

    **`discountPercent` is arithmetic on the two prices, never a number read off the
    page.** The batch's risk note is that a layout change stores a plausible wrong
    discount; a figure derived from two prices that each passed a shape check cannot be a
    "save 70%" banner that happened to match a selector.
    """

    id: uuid.UUID
    retailer: str
    title: str
    url: str
    imageUrl: str | None = None
    formatCode: str | None = None
    price: str
    #: An eBay find's usual price. **A shop's deal: the higher price the app itself saw there in
    #: the last 28 days (AS4, #452), never the shop's own "was"**, which is ``rrp`` or
    #: ``shopSaysWas`` below. A bundle from before AS4 strikes this through and knows neither of
    #: those, so it shows nothing the app cannot stand behind.
    wasPrice: str | None = None
    currency: str
    discountPercent: int | None = None
    #: AG6 (MK53-04): whether ``discountPercent`` may be shown. An eBay find's figure must rest
    #: on 5 or more asks or 3 or more sales; below that the card reads "under the few asks
    #: seen". A shop's deal: true only against a higher price the app saw there (AS4), and
    #: ``discountPercent`` is null otherwise.
    discountBacked: bool = True
    #: AS4, a shop's deal only. The day the app last saw ``wasPrice`` there.
    seenHigherOn: date | None = None
    #: AS4. The recommended retail price the shop shows, at a shop whose "was" is one (Arrow).
    rrp: str | None = None
    #: AS4. The earlier price the shop claims, at any other shop: its word, not the app's.
    shopSaysWas: str | None = None
    #: AS4. The day the price has stood since, once that is 28 days or more.
    samePriceSince: date | None = None
    #: AS4. The multibuy the disc's listing is for, in the page's words ("3 for £45"), and what
    #: one disc costs in it, when that is less than its own price.
    multibuy: str | None = None
    multibuyEach: str | None = None
    #: Null when the title matched no catalogued film. An unmatched deal is **kept** —
    #: it is the evidence the matcher needs work, and hiding it would make a broken
    #: matcher look like a quiet sale page.
    movieId: uuid.UUID | None = None
    tmdbId: int | None = None
    posterPath: str | None = None
    genres: list[str] = Field(default_factory=list)
    #: How long it has been on offer, and whether it was still there at the last run.
    firstSeenAt: UtcDatetime
    lastSeenAt: UtcDatetime
    #: Batch V8, eBay finds only. ``wasPrice`` is the find's usual price: eBay's figure
    #: (asking prices, before postage), lowered to the cheapest shop's recent price when a
    #: New listing's is less (Batch X1). These are the parts, eBay first. Null for a
    #: retailer's own deal.
    usualSources: list[UsualSourceResponse] | None = None
    #: eBay's own sold listings for the film and format, to open in the person's browser.
    soldListingsUrl: str | None = None
    #: Batch X1, eBay finds only: the listing's own condition ("Very good"), and how many
    #: asking prices stand behind ``wasPrice``. Null for a shop's deal, for an eBay find
    #: stored before X1, and (the condition) once a find has expired.
    condition: str | None = None
    usualListings: int | None = Field(default=None, ge=0)


class DealSourceResponse(BaseModel):
    """Batch X2: where deals come from, and when it last answered (UX48-02)."""

    #: "eBay", or a shop's name.
    name: str
    #: eBay: the start of the last scan that read listings. A shop: when its sale page last
    #: gave a deal. Null when it never has.
    lastAnsweredAt: UtcDatetime | None = None


class DealListResponse(BaseModel):
    items: list[DealResponse]
    total: int = Field(ge=0)
    #: Batch X2: each source and when it last answered, for the empty page's words.
    sources: list[DealSourceResponse] = Field(default_factory=list)
    #: Every retailer and genre present in the *unfiltered* feed, so §5.10's filters can
    #: be populated without a second request and without offering a filter that matches
    #: nothing.
    retailers: list[str] = Field(default_factory=list)
    genres: list[str] = Field(default_factory=list)
    #: AS3 (MK61-06): Wanted holds nothing the eBay scan searches for, so it searches for
    #: upgrades of owned films alone, and the page says so.
    wantedEmpty: bool = False


class RetailerDealsOutcomeResponse(BaseModel):
    retailer: str
    ok: bool
    found: int = Field(ge=0)
    kept: int = Field(ge=0)
    skippedOwned: int = Field(ge=0)
    rejected: int = Field(ge=0)
    matched: int = Field(ge=0)
    #: Batch 22b. Cards on the sale page at a single price: listed, not discounted, and
    #: counted apart from `rejected`, which is a card that failed a check.
    notDiscounted: int = Field(default=0, ge=0)
    #: Why the page as a whole was refused. A page-level failure discards every card, so
    #: this is what separates "a quiet sale" from "the selectors have moved".
    pageReasons: list[str] = Field(default_factory=list)
    #: Why the first few rejected cards were rejected (Batch 22b).
    rejectedReasons: list[str] = Field(default_factory=list)
    error: str | None = None
    #: AP1 (#438). Sale pages read and passed, across the shop's listings.
    pagesRead: int = Field(default=0, ge=0)
    #: AP1. Why reading stopped before the shop's last page; the pages before it were kept.
    stopReason: str | None = None


class DealsRunResponse(BaseModel):
    """§5.9's acceptance, as numbers somebody can check against the criterion."""

    dryRun: bool
    #: "populates the `deals` table with ≥ 20 rows"
    written: int = Field(ge=0)
    #: "from ≥ 3 retailers"
    retailersWithDeals: int = Field(ge=0)
    #: "skip already-owned verified against the real `collection_items` table"
    skippedOwned: int = Field(ge=0)
    outcomes: list[RetailerDealsOutcomeResponse]


class DealDismissRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    #: False puts a dismissed deal back, because a mis-tap should not be permanent.
    dismissed: bool = True
