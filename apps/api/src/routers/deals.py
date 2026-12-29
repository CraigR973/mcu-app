"""The deals feed — Batch 22, phases 5.9 and 5.10.

**§5.9's acceptance is a live third-party run, and therefore the owner's.**
`docs/agent-commands/group-start.md` puts scraper runs against real retailers in their
hands, exactly as Batch 19's checkpoint and Batch 23's §3.7 were. `POST /deals/scrape`
exists, is tested against fixtures, and is invoked by a person.

The response to that run is shaped to be **checked against the criterion rather than
believed**: it reports rows written, retailers that produced any, and how many were
skipped as already owned — which are the criterion's own three numbers.
"""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Annotated

import structlog
from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select

from src.auth import AdminUser, FullAccessUser
from src.clock import utcnow
from src.ebay.estimate import search_query, sold_listings_url
from src.matching.engine import searchable_title
from src.models.deal import Deal, live_deal
from src.models.ebay_watch import EbayWatchRun
from src.models.movie import Movie
from src.routers.movies import Database
from src.schemas.deals import (
    DealDismissRequest,
    DealListResponse,
    DealResponse,
    DealSourceResponse,
    DealsRunResponse,
    RetailerDealsOutcomeResponse,
    UsualSourceResponse,
)
from src.services.audit import record_action
from src.services.ebay_watch.catalogue import nothing_wanted
from src.services.ebay_watch.scan import EBAY, deal_backed
from src.services.scraping.deals import offer_each
from src.services.scraping.deals_runner import run_deals_scrape
from src.services.scraping.sale_prices import Standing, standings

router = APIRouter(prefix="/api/v1", tags=["deals"])

logger = structlog.get_logger()

#: How many deals are sent unless more are asked for. Generous because a sale is a browsing
#: surface rather than a search result, and the whole point is to scroll it.
#:
#: **There is no upper bound** (#469). Until then 200 was the most, so the rest of a longer feed
#: could not be reached. "Show more" asks for one longer list rather than a second page, so a
#: deal dismissed or found in between can neither repeat one nor skip one. Every live deal is
#: read and ordered here whatever is asked for: the figure only says how many are sent.
DEFAULT_LIMIT = 60


def _genres(movie: Movie | None) -> list[str]:
    if movie is None or not movie.genres:
        return []
    return [str(entry.get("name")) for entry in movie.genres if entry.get("name")]


def _is_ebay_find(deal: Deal) -> bool:
    return deal.retailer_id is None and deal.retailer_name_snapshot == EBAY


def _usual_sources(deal: Deal) -> list[UsualSourceResponse] | None:
    """An eBay find's usual price and its parts (Batch V8).

    A find stored before V8 has no parts recorded, and its ``was_price`` was eBay's figure
    alone, so that is what it says.
    """
    if not _is_ebay_find(deal) or deal.was_price is None:
        return None
    if deal.usual_sources:
        return [UsualSourceResponse(**source) for source in deal.usual_sources]
    return [UsualSourceResponse(source=EBAY, price=str(deal.was_price))]


def _sold_listings_url(deal: Deal, movie: Movie | None) -> str | None:
    """eBay's sold listings for the find's film and format, searched as its usual price was."""
    if not _is_ebay_find(deal) or movie is None or deal.format_code is None:
        return None
    title = searchable_title(movie.title, identified=movie.tmdb_id is not None)
    return sold_listings_url(search_query(title, deal.format_code))


async def _shop_standings(db: Database, deals: list[Deal]) -> dict[uuid.UUID, Standing]:
    """What the app has seen for itself of each shop deal's price (AS4)."""
    return await standings(db, [deal for deal in deals if not _is_ebay_find(deal)], now=utcnow())


def _backed_percent(deal: Deal, standing: Standing | None) -> int | None:
    """The percentage the app can stand behind, or ``None``: what is shown, sorted and filtered.

    An eBay find's rests on enough asks or sales (AG6, #399), a shop's on a higher price the
    app saw there in the last 28 days (AS4, #452), never on the shop's own "was".
    """
    if _is_ebay_find(deal):
        return deal.discount_percent if deal_backed(deal) else None
    return standing.percent(deal.price) if standing is not None else None


def _best_first(deal: Deal, percent: int | None) -> tuple[int, int, Decimal, str, str]:
    """The feed's order: backed percentages, largest first; then what is new, cheapest first.

    A deal with no backed percentage is never ranked by the one its shop claims, so what is
    left to order it by is what the app knows: the day it first saw it, and its price. The id
    settles the rest (one disc at two shops, say), so a longer list always begins with the
    shorter one.
    """
    return (
        -(percent or 0),
        -deal.first_seen_at_utc.toordinal(),
        deal.price,
        deal.title_snapshot,
        str(deal.id),
    )


def _to_response(deal: Deal, movie: Movie | None, standing: Standing | None = None) -> DealResponse:
    shop = None if _is_ebay_find(deal) else standing or Standing()
    was = deal.was_price if shop is None else shop.higher_price
    claimed = str(deal.was_price) if shop is not None and deal.was_price is not None else None
    each = offer_each(shop.offer) if shop is not None else None
    return DealResponse(
        id=deal.id,
        retailer=deal.retailer_name_snapshot,
        title=deal.title_snapshot,
        url=deal.url,
        imageUrl=deal.image_url,
        formatCode=deal.format_code,
        price=str(deal.price),
        wasPrice=str(was) if was is not None else None,
        currency=deal.currency,
        discountPercent=deal.discount_percent if shop is None else shop.percent(deal.price),
        discountBacked=_backed_percent(deal, shop) is not None,
        seenHigherOn=shop.higher_on if shop is not None else None,
        rrp=claimed if shop is not None and shop.rrp else None,
        shopSaysWas=claimed if shop is not None and not shop.rrp else None,
        samePriceSince=shop.since if shop is not None else None,
        multibuy=shop.offer if shop is not None else None,
        multibuyEach=str(each) if each is not None and each < deal.price else None,
        movieId=deal.movie_id,
        tmdbId=deal.tmdb_id,
        posterPath=movie.poster_path if movie else None,
        genres=_genres(movie),
        firstSeenAt=deal.first_seen_at_utc,
        lastSeenAt=deal.last_seen_at_utc,
        usualSources=_usual_sources(deal),
        soldListingsUrl=_sold_listings_url(deal, movie),
        condition=deal.listing_condition,
        usualListings=deal.usual_listings,
    )


@router.get("/deals", response_model=DealListResponse)
async def list_deals(
    _user: FullAccessUser,
    db: Database,
    retailer: Annotated[str | None, Query()] = None,
    genre: Annotated[str | None, Query()] = None,
    format_code: Annotated[str | None, Query(alias="formatCode")] = None,
    min_discount: Annotated[int | None, Query(alias="minDiscount", ge=0, le=99)] = None,
    limit: Annotated[int, Query(ge=1)] = DEFAULT_LIMIT,
) -> DealListResponse:
    """§5.10's filters: genre, discount %, retailer, format.

    **Dismissed deals are excluded and there is no way to ask for them.** §5.10's
    acceptance is *"dismissed items don't reappear"*, and an `includeDismissed` flag
    would be a way for them to. Putting one back is
    `POST /deals/{id}/dismiss {"dismissed": false}` — an act, not a view.

    Genre is filtered in Python rather than in SQL. `movies.genres` is a JSONB array of
    objects, and the containment query that would do this in Postgres needs a GIN index
    this table has no other use for — against a few hundred live deals, the join is
    already the expensive part.

    **Ordered and filtered by backed percentages only (AS4, #452).** So every live deal is
    read and ordered here: until AS4 the 200 with the largest *claimed* discounts were, which
    would now drop deals by a figure the page no longer shows.
    """
    rows = (
        await db.execute(
            select(Deal, Movie)
            .outerjoin(Movie, Movie.id == Deal.movie_id)
            .where(live_deal(utcnow()))
        )
    ).all()
    seen = await _shop_standings(db, [deal for deal, _ in rows])
    backed = {deal.id: _backed_percent(deal, seen.get(deal.id)) for deal, _ in rows}
    rows = sorted(rows, key=lambda row: _best_first(row[0], backed[row[0].id]))

    # The unfiltered vocabulary, so the filter controls can offer only what is there.
    all_retailers = sorted({deal.retailer_name_snapshot for deal, _ in rows})
    all_genres = sorted({name for _, movie in rows for name in _genres(movie)})

    items: list[DealResponse] = []
    for deal, movie in rows:
        if retailer and deal.retailer_name_snapshot != retailer:
            continue
        if format_code and deal.format_code != format_code:
            continue
        if min_discount and (backed[deal.id] or 0) < min_discount:
            continue
        if genre and genre not in _genres(movie):
            continue
        items.append(_to_response(deal, movie, seen.get(deal.id)))

    return DealListResponse(
        items=items[:limit],
        total=len(items),
        retailers=all_retailers,
        genres=all_genres,
        sources=await _sources(db),
        wantedEmpty=await nothing_wanted(db),
    )


async def _sources(db: Database) -> list[DealSourceResponse]:
    """eBay and each shop that has ever given a deal, with when each last answered (X2).

    The empty page said "The sale pages have not been scraped yet" while the eBay scan, the
    main source since T8a, was blind. Now it can say when each source last answered.
    """
    ebay = await db.scalar(
        select(func.max(EbayWatchRun.started_utc)).where(EbayWatchRun.listings_seen > 0)
    )
    shops = (
        await db.execute(
            select(Deal.retailer_name_snapshot, func.max(Deal.last_seen_at_utc))
            .where(Deal.retailer_name_snapshot != EBAY)
            .group_by(Deal.retailer_name_snapshot)
            .order_by(Deal.retailer_name_snapshot)
        )
    ).all()
    return [
        DealSourceResponse(name=EBAY, lastAnsweredAt=ebay),
        *(DealSourceResponse(name=name, lastAnsweredAt=seen) for name, seen in shops),
    ]


@router.post("/deals/{deal_id}/dismiss", response_model=DealResponse)
async def dismiss_deal(
    deal_id: uuid.UUID,
    payload: DealDismissRequest,
    user: AdminUser,
    db: Database,
) -> DealResponse:
    """§5.10's one-tap dismiss — and its undo.

    **A soft state, not a delete.** Tonight's scrape will re-find the same deal on the
    same URL, so "doesn't reappear" has to be something the row remembers; a deleted row
    would simply be re-created. `deals_runner._upsert` preserves this column for exactly
    that reason.
    """
    deal = await db.get(Deal, deal_id)
    if deal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found")

    deal.dismissed_at_utc = utcnow() if payload.dismissed else None
    deal.dismissed_by = user.id if payload.dismissed else None
    record_action(
        db,
        user_id=user.id,
        action_type="update",
        target_table="deals",
        target_id=deal.id,
        changes={"dismissed": payload.dismissed, "title": deal.title_snapshot},
    )
    await db.commit()
    await db.refresh(deal)

    movie = await db.get(Movie, deal.movie_id) if deal.movie_id else None
    seen = await _shop_standings(db, [deal])
    return _to_response(deal, movie, seen.get(deal.id))


@router.post("/deals/scrape", response_model=DealsRunResponse)
async def scrape_deals(
    _user: AdminUser,
    db: Database,
    dry_run: Annotated[bool, Query(alias="dryRun")] = True,
) -> DealsRunResponse:
    """§5.9's run. **Dry by default, because this hits real shops.**

    The same default `POST /scrapers/run` carries, for the same reason: a live run against
    somebody else's website is something a person should have to ask for twice.

    The response carries the criterion's own three numbers — rows written, retailers that
    produced any, and how many were skipped as already owned — so the acceptance can be
    read off it rather than inferred.
    """
    summary = await run_deals_scrape(db, dry_run=dry_run)
    logger.info(
        "deals_run_complete",
        dry_run=dry_run,
        written=summary.written,
        retailers=summary.retailers_with_deals,
        skipped_owned=summary.skipped_owned,
    )
    return DealsRunResponse(
        dryRun=dry_run,
        written=summary.written,
        retailersWithDeals=summary.retailers_with_deals,
        skippedOwned=summary.skipped_owned,
        outcomes=[
            RetailerDealsOutcomeResponse(
                retailer=outcome.retailer,
                ok=outcome.ok,
                found=outcome.found,
                kept=outcome.kept,
                skippedOwned=outcome.skipped_owned,
                rejected=outcome.rejected,
                matched=outcome.matched,
                notDiscounted=outcome.not_discounted,
                pageReasons=outcome.page_reasons,
                rejectedReasons=outcome.rejected_reasons,
                error=outcome.error,
                pagesRead=outcome.pages_read,
                stopReason=outcome.stop_reason,
            )
            for outcome in summary.outcomes
        ],
    )


@router.get("/deals/count", response_model=dict[str, int])
async def deals_count(_user: FullAccessUser, db: Database) -> dict[str, int]:
    """How many live deals there are, for the nav badge."""
    total = await db.scalar(select(func.count(Deal.id)).where(live_deal(utcnow())))
    return {"count": int(total or 0)}
