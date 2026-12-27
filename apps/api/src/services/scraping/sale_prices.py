"""What the app has itself seen a sale disc sell at — AS4 (MK61-02, #452).

**A shop's "was" price is the shop's word.** Until AS4 Deals struck it through, badged it green
and sorted by it. On 24 Dec all 135 Arrow deals were measured against the recommended retail
price, and of the four deals whose earlier prices the app happened to hold, two were at the
shop's everyday price. So the nightly sale check now writes down what each disc on a sale page
sold at (``sale_prices``, one row a night per address), and a percentage is given only against a
higher price the app saw at that address in the last :data:`SEEN_WINDOW`. AG6 (#399) made eBay's
figures earn their percentage the same way.

    each night     every card with a believable price ─► sale_prices (28 nights kept)
    Deals reads    the most recent higher price  ─► struck price and badge
                   the same price for 28 days    ─► "At this price since …"
                   neither                       ─► "RRP £x", or "the shop says was £x"

**What counts as seen:** this table, and the shop price check's own rows (``price_checks``) for
the same shop and address. Its rolled-up history (``price_history_daily``) keeps no address and
starts at 90 days old, so it cannot say anything here.
"""

from __future__ import annotations

import re
import uuid
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from urllib.parse import parse_qs, urlsplit

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.deal import Deal
from src.models.price_check import PRICED, PriceCheck
from src.models.sale_price import SalePrice
from src.models.wanted import Retailer
from src.services.scraping.builtins import deals_config_for
from src.services.scraping.deals import (
    MAX_DISCOUNT_PERCENT,
    MIN_DISCOUNT_PERCENT,
    DealCandidate,
    discount_between,
)

#: How recently the app must have seen the higher price for a badge; how long a price must have
#: stood to be "at this price since"; and so how long a night's row is kept.
SEEN_WINDOW = timedelta(days=28)

#: The longest a disc can go unread without its run at one price starting again. Arrow's
#: listings are read to five pages and its discs move on and off them, and a shop can refuse a
#: night or two; past a week out of sight the app cannot say the price stood.
RUN_GAP = timedelta(days=7)

#: A shop and a disc's address there.
_Key = tuple[uuid.UUID, str]

#: Shopify links the same product from a collection and from a search.
_COLLECTION = re.compile(r"^/collections/[^/]+(?=/products/)")


def sale_address(url: str | None) -> str:
    """A disc's page at a shop, in one form whichever page linked to it.

    A sale page links "/collections/sale/products/castle-freak…" and a search links
    "/products/castle-freak…?_pos=1&_sid=…&_ss=r", with a new ``_sid`` every night. The query is
    dropped except Shopify's ``variant``, which names a different disc at a different price.
    """
    parts = urlsplit((url or "").strip())
    if not parts.hostname:
        return ""
    path = _COLLECTION.sub("", parts.path).rstrip("/")
    variant = parse_qs(parts.query).get("variant")
    return f"{parts.hostname.removeprefix('www.')}{path}" + (
        f"?variant={variant[0]}" if variant else ""
    )


def compares_with_rrp(name: str, config: dict[str, object] | None) -> bool:
    """Whether a shop's "was" is a recommended retail price rather than its own earlier price.

    Read from the selector the price is read with, which names it: Arrow's (and Zavvi's) is the
    span the page tags ``data-product-price="rrp"``. The shop's stored settings come first, so
    this needs no change to them; the built-in one answers for a shop whose row has none.
    """
    was = (config or {}).get("was") or (deals_config_for(name) or {}).get("was")
    return isinstance(was, str) and "rrp" in was.lower()


# ---------------------------------------------------------------------------
# Writing: each night's prices
# ---------------------------------------------------------------------------


async def record_sale_prices(
    db: AsyncSession,
    retailer_id: uuid.UUID,
    cards: Iterable[tuple[DealCandidate, str | None]],
    *,
    today: date,
) -> int:
    """Write down what each card sold at today, and the listing's multibuy. Returns how many.

    **The first price of a day stands.** A later run the same day ("Save deals" by hand) adds
    only addresses not read yet: a disc read at £22 at 03:00 and £18 in the afternoon was still
    seen at £22. One address read at two prices in one run is left out, since nothing says which
    is the disc's.
    """
    prices: dict[str, tuple[Decimal, str | None]] = {}
    unclear: set[str] = set()
    for card, offer in cards:
        address = sale_address(card.url)
        if not address or card.price is None:
            continue
        if address in prices and prices[address][0] != card.price:
            unclear.add(address)
        prices.setdefault(address, (card.price, offer))
    if not prices:
        return 0

    before = {
        row.address: row
        for row in await db.scalars(
            select(SalePrice)
            .where(SalePrice.retailer_id == retailer_id)
            .distinct(SalePrice.address)
            .order_by(SalePrice.address, SalePrice.seen_on.desc())
        )
    }
    rows = []
    for address, (price, offer) in prices.items():
        last = before.get(address)
        if address in unclear or (last is not None and last.seen_on >= today):
            continue
        stands = last is not None and last.price == price and today - last.seen_on <= RUN_GAP
        rows.append(
            {
                "id": uuid.uuid4(),
                "retailer_id": retailer_id,
                "address": address,
                "seen_on": today,
                "price": price,
                "same_price_since": last.same_price_since if last and stands else today,
                "offer": offer,
            }
        )
    if rows:
        await db.execute(
            insert(SalePrice).values(rows).on_conflict_do_nothing(constraint="uq_sale_price_night")
        )
    return len(rows)


async def forget_old_sale_prices(db: AsyncSession, *, today: date) -> None:
    """Drop the nights no badge can use: about 350 cards a night stay about 10,000 rows.

    A price that still stands loses nothing by it: its newest row carries when it began.
    """
    await db.execute(delete(SalePrice).where(SalePrice.seen_on < today - SEEN_WINDOW))


# ---------------------------------------------------------------------------
# Reading: what a deal's card may say
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Standing:
    """What the app can say for itself about one shop deal's price."""

    #: The shop's "was" is a recommended retail price, not a price it sold at.
    rrp: bool = False
    #: The most recent higher price the app saw at this address, and when it last saw it.
    higher_price: Decimal | None = None
    higher_on: date | None = None
    #: The price has stood since this day, once that is :data:`SEEN_WINDOW` or more.
    since: date | None = None
    #: The multibuy the disc's listing is for ("3 for £45").
    offer: str | None = None

    def percent(self, price: Decimal) -> int | None:
        """The only percentage a shop's deal may show: against the price the app saw."""
        return discount_between(price, self.higher_price)


def _is_real_drop(price: Decimal, higher: Decimal) -> bool:
    """A higher price that makes a saving, by the bounds a shop's own "was" is held to."""
    percent = discount_between(price, higher)
    return percent is not None and MIN_DISCOUNT_PERCENT <= percent < MAX_DISCOUNT_PERCENT


async def standings(
    db: AsyncSession, deals: Sequence[Deal], *, now: datetime
) -> dict[uuid.UUID, Standing]:
    """Each shop deal's :class:`Standing`, by the deal's id. ``deals`` holds no eBay find."""
    if not deals:
        return {}
    shop_ids = {deal.retailer_id for deal in deals if deal.retailer_id is not None}
    settings = {
        shop_id: config
        for shop_id, config in (
            await db.execute(
                select(Retailer.id, Retailer.scraper_config).where(Retailer.id.in_(shop_ids))
            )
        ).tuples()
    }
    window_start = now.date() - SEEN_WINDOW

    #: Each price seen at an address in the window, with the last day it was seen.
    seen: defaultdict[_Key, list[tuple[date, Decimal]]] = defaultdict(list)
    for shop_id, address, price, last_day in (
        await db.execute(
            select(
                SalePrice.retailer_id,
                SalePrice.address,
                SalePrice.price,
                func.max(SalePrice.seen_on),
            )
            .where(SalePrice.retailer_id.in_(shop_ids), SalePrice.seen_on >= window_start)
            .group_by(SalePrice.retailer_id, SalePrice.address, SalePrice.price)
        )
    ).tuples():
        seen[(shop_id, address)].append((last_day, price))
    latest = {
        (row.retailer_id, row.address): row
        for row in await db.scalars(
            select(SalePrice)
            .where(SalePrice.retailer_id.in_(shop_ids), SalePrice.seen_on >= window_start)
            .distinct(SalePrice.retailer_id, SalePrice.address)
            .order_by(SalePrice.retailer_id, SalePrice.address, SalePrice.seen_on.desc())
        )
    }

    #: The price check's own readings, back to the oldest run a card could name.
    checked: defaultdict[_Key, list[tuple[date, Decimal]]] = defaultdict(list)
    oldest = min([window_start, *(row.same_price_since for row in latest.values())])
    for checked_shop, url, price, checked_at in (
        await db.execute(
            select(PriceCheck.retailer_id, PriceCheck.url, PriceCheck.price, PriceCheck.checked_at)
            .join(Retailer, Retailer.id == PriceCheck.retailer_id)
            .where(
                PriceCheck.retailer_id.in_(shop_ids),
                PriceCheck.currency == Retailer.currency,
                PriceCheck.checked_at >= datetime.combine(oldest, time.min),
                PRICED,
            )
        )
    ).tuples():
        if checked_shop is not None:
            checked[(checked_shop, sale_address(url))].append((checked_at.date(), price))

    found: dict[uuid.UUID, Standing] = {}
    for deal in deals:
        config = settings.get(deal.retailer_id) if deal.retailer_id is not None else None
        rrp = compares_with_rrp(deal.retailer_name_snapshot, config)
        if deal.retailer_id is None:
            found[deal.id] = Standing(rrp=rrp)
            continue
        key = (deal.retailer_id, sale_address(deal.url))
        checks = checked.get(key, [])
        # Only prices seen up to the night this price was: a disc back at full price tonight
        # does not make last night's sale price, still on the page for a day, a saving.
        last_seen = deal.last_seen_at_utc.date()
        higher = [
            (day, price)
            for day, price in [*seen.get(key, []), *checks]
            if window_start <= day <= last_seen and _is_real_drop(deal.price, price)
        ]
        # The most recent, which is the price it came down from, not the highest of the month;
        # of two on one day, the lower.
        came_down_from = max(higher, key=lambda sight: (sight[0], -sight[1]), default=None)
        row = latest.get(key)
        since = None
        if (
            row is not None
            and row.price == deal.price
            and row.seen_on - row.same_price_since >= SEEN_WINDOW
            and all(price == deal.price or day < row.same_price_since for day, price in checks)
        ):
            since = row.same_price_since
        found[deal.id] = Standing(
            rrp=rrp,
            higher_price=came_down_from[1] if came_down_from else None,
            higher_on=came_down_from[0] if came_down_from else None,
            since=since,
            offer=row.offer if row is not None else None,
        )
    return found
