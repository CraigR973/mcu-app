"""AS4 (MK61-02, #452): a "was" price the app has seen. The database cases run in CI.

Wave 3 (`docs/reviews/BATCH_61_PRICES_VALUE_DEALS_REVIEW.md`): every shop "was" was struck
through, badged green and sorted on; all 135 Arrow deals were against RRP, and two of the four
deals with a recorded history were at the shop's everyday price.

**What this proves:** the sale check writes down what every believable card sold at, once a
night, and forgets it after 28 days without losing how long a price has stood; a percentage is
given, sorted and filtered on only against a higher price the app saw at that address in those
28 days, by the sale check or by the shop price check; an RRP is called one, by the settings the
shops hold today; and a listing's multibuy is read only where the page names itself.

**What it does not:** Arrow's live page. Its breadcrumb's words are the 22 Dec capture's; the
markup round them was not captured, so the platform's own (Zavvi's, captured whole) stands in.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator, Callable
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.auth import get_current_user
from src.clock import utcnow
from src.database import get_db
from src.main import app
from src.models.deal import Deal
from src.models.price_check import ANOTHER_YEAR, PriceCheck
from src.models.profile import Profile, UserRole
from src.models.sale_price import SalePrice
from src.models.wanted import Retailer
from src.services.scraping import deals_runner
from src.services.scraping.builtins import applied_scraper_config
from src.services.scraping.deals import (
    DealCandidate,
    extract_deals,
    judge_cards,
    listing_offer,
    offer_each,
)
from src.services.scraping.fetcher import FetchedPage, FetchError
from src.services.scraping.sale_prices import (
    RUN_GAP,
    SEEN_WINDOW,
    compares_with_rrp,
    forget_old_sale_prices,
    record_sale_prices,
    sale_address,
)

FIXTURES = Path(__file__).parent / "fixtures"
SECOND_SIGHT = "https://secondsightfilms.co.uk/collections/sale"
ARROW_BLURAY = "https://www.arrowfilms.com/c/offers/multibuy/blu-ray/"
ARROW_UHD = "https://www.arrowfilms.com/c/offers/multibuy/uhds/"


def _page(name: str) -> str:
    return (FIXTURES / name).read_text()


# ---------------------------------------------------------------------------
# One address per disc, however it was reached
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("sale", "search"),
    [
        (  # 101 Films, both as stored in production on 27 Dec
            "https://101-films-store.com/collections/sale/products/"
            "castle-freak-1995-standard-edition-blu-ray",
            "https://101-films-store.com/products/castle-freak-1995-standard-edition-blu-ray"
            "?_pos=1&_sid=d7c6874cd&_ss=r",
        ),
        (  # Arrow
            "https://www.arrowfilms.com/p/deep-red-4k-uhd/13502558/",
            "https://www.arrowfilms.com/p/deep-red-4k-uhd/13502558",
        ),
    ],
)
def test_a_sale_link_and_a_search_link_are_one_address(sale: str, search: str) -> None:
    assert sale_address(sale) == sale_address(search) != ""


def test_two_discs_are_two_addresses() -> None:
    base = "https://secondsightfilms.co.uk/products/dog-soldiers"
    # A Shopify variant is another edition at another price, so it keeps its own address.
    assert sale_address(f"{base}?variant=1&_ss=r") != sale_address(f"{base}?variant=2")
    assert sale_address(f"{base}?variant=1") != sale_address(base)
    assert sale_address(f"{base}-4k") != sale_address(base)
    assert sale_address("/products/dog-soldiers") == sale_address(None) == ""


# ---------------------------------------------------------------------------
# An RRP is called one, on the settings the shops hold today
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("shop", "stored_was", "rrp"),
    [  # Each enabled shop's `was` selector as stored in production on 27 Dec.
        ("Arrow Video", "[data-product-price='rrp']", True),
        ("101 Films", ".was .money, s .money", False),
        ("Second Sight", ".price--on-sale s.price-item--regular", False),
        ("Powerhouse Films", ".product-price__compare, s .money", False),
    ],
)
def test_a_shops_was_is_an_rrp_only_where_its_selector_says_so(
    shop: str, stored_was: str, rrp: bool
) -> None:
    assert compares_with_rrp(shop, {"was": stored_was}) is rrp
    # With no stored selector (a shop row removed), the built-in one answers the same.
    assert compares_with_rrp(shop, {}) is compares_with_rrp(shop, None) is rrp


def test_a_shop_nobody_configured_claims_a_was_not_an_rrp() -> None:
    assert compares_with_rrp("A shop added by hand", {"was": ".old-price"}) is False
    assert compares_with_rrp("A shop added by hand", None) is False


# ---------------------------------------------------------------------------
# The multibuy, in the listing's own words
# ---------------------------------------------------------------------------


def test_the_multibuy_is_read_from_arrows_own_breadcrumb_words() -> None:
    """ "Home Offers 2 for £40 on selected UHDs", as Arrow's page said it on 22 Dec."""
    assert listing_offer(_page("arrow_multibuy_uhd_page99_empty.html")) == "2 for £40"


def _breadcrumbed(name: str, *, before: str = "", after: str = "") -> str:
    """The platform's own breadcrumb, as captured whole on Zavvi's flash-deals page."""
    return (
        f"<html><body>{before}<div><nav aria-label='Breadcrumbs' class='breadcrumb skin mb-6 p-0'>"
        "<ol class='breadcrumb-list-item px-4'><li><a class='breadcrumb-link' href='/'>Home</a>"
        "</li><li aria-current='page' class='flex w-full items-center'>"
        f"<span>{name}</span></li></ol></nav></div>{after}</body></html>"
    )


def test_the_multibuy_is_read_from_the_platforms_breadcrumb_and_heading() -> None:
    assert listing_offer(_breadcrumbed("3 for £45 on selected Blu-rays")) == "3 for £45"
    assert listing_offer(_page("zavvi_2_for_30_4k.html")) == "2 for £30"  # its h1


def test_an_offer_advertised_elsewhere_on_the_page_is_not_the_listings() -> None:
    # 101 Films' menu says "2 for £10" on every page, its sale included.
    assert "2 for £10" in _page("101films_sale_page5_empty.html")
    assert listing_offer(_page("101films_sale_page5_empty.html")) is None
    # Zavvi's landing page heads a carousel "2 FOR £30 4K"; the page itself is "MEGA Film Deals".
    assert listing_offer(_page("zavvi_flash_deals_film.html")) is None
    banner = (
        "<div class='banner'>3 for £45 on Blu-ray</div><nav><a>Offers</a><a>3 for £45</a></nav>"
    )
    assert listing_offer(_breadcrumbed("Sale", before=banner)) is None
    # And it does not muddle a listing that does name itself.
    assert listing_offer(_breadcrumbed("2 for £40 on UHDs", before=banner)) == "2 for £40"


def test_a_page_that_names_two_offers_or_none_gives_no_label() -> None:
    two = _breadcrumbed("2 for £40", after="<h1>3 for £45</h1>")
    assert listing_offer(two) is None
    assert listing_offer(_breadcrumbed("Limited editions", after="<h1>Sale</h1>")) is None
    assert listing_offer(_page("arrow_multibuy_bluray_page1.html")) is None  # trimmed to its grid


def test_what_one_disc_costs_in_a_multibuy() -> None:
    assert offer_each("3 for £45") == Decimal("15.00")
    assert offer_each("3 for £50") == Decimal("16.67")
    assert offer_each(None) is None


# ---------------------------------------------------------------------------
# Every believable card is written down, once a night
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def db(db_conn: AsyncConnection) -> AsyncIterator[AsyncSession]:
    session = AsyncSession(
        bind=db_conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )
    try:
        yield session
    finally:
        await session.close()
        app.dependency_overrides.clear()


async def _shop(db: AsyncSession, name: str = "101 Films", **config: Any) -> Retailer:
    settings = applied_scraper_config(name) or {}
    shop = Retailer(
        id=uuid.uuid4(),
        name=name,
        base_url="https://shop.test",
        scraper_type="built_in",
        scraper_config={**settings, **config},
        enabled=True,
        currency="GBP",
    )
    db.add(shop)
    await db.flush()
    return shop


def _card(price: str, url: str = "https://shop.test/p/heat/", was: str | None = None) -> Any:
    return (
        DealCandidate(
            title="Heat Blu-ray",
            price=Decimal(price),
            was_price=Decimal(was) if was else None,
            currency="GBP",
            url=url,
        ),
        None,
    )


async def _rows(db: AsyncSession, shop: Retailer) -> list[SalePrice]:
    return list(
        await db.scalars(
            select(SalePrice)
            .where(SalePrice.retailer_id == shop.id)
            .order_by(SalePrice.address, SalePrice.seen_on)
        )
    )


def test_a_full_price_card_is_kept_and_a_card_that_fails_a_check_is_not() -> None:
    """Second Sight's page: one discounted card and fifteen at a single price. Ten of the
    fifteen are kept with the deal; the other five name no disc format ("Betty Blue"), so the
    check could never make a deal of them. A card whose price is not believed is not kept."""
    config = applied_scraper_config("Second Sight")
    assert config is not None
    cards = extract_deals(_page("secondsight_sale_collection.html"), config, page_url=SECOND_SIGHT)
    judged = judge_cards(cards, retailer_host="secondsightfilms.co.uk")
    assert (len(judged.deals), judged.not_discounted, len(judged.priced)) == (1, 15, 11)

    def odd(**changes: Any) -> DealCandidate:
        base = {
            "title": "Heat Blu-ray",
            "price": Decimal("18.00"),
            "was_price": None,
            "currency": "GBP",
            "url": "https://secondsightfilms.co.uk/products/heat",
        }
        return DealCandidate(**{**base, **changes})

    unbelieved = [
        odd(currency="USD"),
        odd(price=None),
        odd(price=Decimal("0.10")),
        odd(title="Heat T-Shirt", url="https://secondsightfilms.co.uk/products/tee"),
        odd(url="https://ads.example/heat-blu-ray"),
        odd(was_price=Decimal("18.00")),  # one node read twice
    ]
    judged = judge_cards(unbelieved, retailer_host="secondsightfilms.co.uk")
    assert judged.priced == []
    # Only the counts the outcome already had, and unchanged by keeping prices.
    assert (judged.not_discounted, judged.rejected) == (4, 2)


async def test_a_night_is_one_row_an_address_and_the_days_first_price_stands(
    db: AsyncSession,
) -> None:
    shop = await _shop(db)
    day = date(2026, 12, 28)
    other = "https://shop.test/p/ronin/"
    assert await record_sale_prices(db, shop.id, [_card("22.00")], today=day) == 1
    # "Save deals" by hand that afternoon: the disc is £18 now, and was still seen at £22.
    again = [_card("18.00"), _card("9.00", other)]
    assert await record_sale_prices(db, shop.id, again, today=day) == 1

    assert [(row.address, row.price) for row in await _rows(db, shop)] == [
        ("shop.test/p/heat", Decimal("22.00")),
        ("shop.test/p/ronin", Decimal("9.00")),
    ]


async def test_an_address_read_at_two_prices_at_once_is_left_out(db: AsyncSession) -> None:
    shop = await _shop(db)
    cards = [_card("18.00"), _card("22.00", "https://shop.test/p/heat/?colour=2"), _card("18.00")]
    assert await record_sale_prices(db, shop.id, cards, today=date(2026, 12, 28)) == 0


async def test_a_standing_price_keeps_its_first_day_after_its_first_rows_are_gone(
    db: AsyncSession,
) -> None:
    """Forty nights at £18: the rows are the last 28 days' and the newest still says when it
    began, so the table stays small and "At this price since" stays true."""
    shop = await _shop(db)
    first = date(2026, 12, 28)
    for night in range(41):
        today = first + timedelta(days=night)
        await record_sale_prices(db, shop.id, [_card("18.00")], today=today)
        await forget_old_sale_prices(db, today=today)

    rows = await _rows(db, shop)
    assert len(rows) == SEEN_WINDOW.days + 1
    assert (rows[0].seen_on, rows[-1].seen_on) == (date(2027, 1, 9), date(2027, 2, 6))
    assert {row.same_price_since for row in rows} == {first}


async def test_a_new_price_or_a_week_out_of_sight_starts_the_run_again(db: AsyncSession) -> None:
    shop = await _shop(db)
    first = date(2026, 12, 28)

    async def night(days: int, price: str) -> date:
        today = first + timedelta(days=days)
        await record_sale_prices(db, shop.id, [_card(price)], today=today)
        return (await _rows(db, shop))[-1].same_price_since

    assert await night(0, "18.00") == first
    assert await night(RUN_GAP.days, "18.00") == first  # off the pages read, and back
    assert await night(8, "17.00") == first + timedelta(days=8)
    assert await night(9, "18.00") == first + timedelta(days=9)
    assert await night(9 + RUN_GAP.days + 1, "18.00") == first + timedelta(days=17)


async def test_the_sale_check_writes_every_card_with_its_listings_multibuy(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The real runner over the captured pages. Arrow's UHD listing is given the breadcrumb the
    platform draws round the words Arrow's own page had; its Blu-ray listing, trimmed to its
    grid, names no offer, so its cards carry none."""
    uhd = _page("arrow_multibuy_uhd_page1.html").replace(
        "<html><body>", _breadcrumbed("2 for £40 on selected UHDs").split("</body>")[0]
    )
    pages = {
        ARROW_BLURAY: _page("arrow_multibuy_bluray_page1.html"),
        ARROW_UHD: uhd,
        SECOND_SIGHT: _page("secondsight_sale_collection.html"),
    }

    async def fetch(url: str) -> FetchedPage:
        if url not in pages:
            raise FetchError("The page answered 404")
        return FetchedPage(url=url, status=200, html=pages[url], final_url=url)

    async def no_wait(seconds: float) -> None:
        del seconds

    monkeypatch.setattr(deals_runner, "fetch_page", fetch)
    monkeypatch.setattr(deals_runner, "_pause", no_wait)
    arrow, second_sight = await _shop(db, "Arrow Video"), await _shop(db, "Second Sight")
    arrow.base_url, arrow.deals_url = "https://www.arrowfilms.com", ARROW_BLURAY
    second_sight.base_url, second_sight.deals_url = "https://secondsightfilms.co.uk", SECOND_SIGHT
    await db.flush()

    for shop in (arrow, second_sight):
        await deals_runner.scrape_retailer_deals(db, shop, dry_run=True)
        assert await _rows(db, shop) == []
        assert (await deals_runner.scrape_retailer_deals(db, shop)).ok

    offers = [(row.offer, "blu-ray" in row.address) for row in await _rows(db, arrow)]
    # Eleven of the Blu-ray listing's twelve: Exorcist II is out of stock and shows no price.
    assert sorted(offers, key=str) == [("2 for £40", False)] * 12 + [(None, True)] * 11
    # One deal, eleven prices seen: the ten at full price are the ones a later drop needs.
    assert len(await _rows(db, second_sight)) == 11
    kept = await db.scalar(select(func.count(Deal.id)).where(Deal.retailer_id == second_sight.id))
    assert kept == 1


async def test_a_run_forgets_what_no_badge_can_use(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    shop = await _shop(db)
    today = utcnow().date()
    for days in (SEEN_WINDOW.days + 1, SEEN_WINDOW.days):
        await _saw(db, shop, "22.00", days_ago=days)

    await deals_runner.run_deals_scrape(db, dry_run=True, commit=False)
    assert len(await _rows(db, shop)) == 2
    await deals_runner.run_deals_scrape(db, commit=False)
    assert [row.seen_on for row in await _rows(db, shop)] == [today - SEEN_WINDOW]


# ---------------------------------------------------------------------------
# What Deals says of a shop's price
# ---------------------------------------------------------------------------


async def _deal(
    db: AsyncSession,
    shop: Retailer | None,
    price: str = "18.00",
    *,
    says: str | None = "24.99",
    slug: str = "heat",
    seen_days_ago: int = 0,
    first_days_ago: int = 0,
    **columns: Any,
) -> Deal:
    now = utcnow()
    deal = Deal(
        id=uuid.uuid4(),
        retailer_id=shop.id if shop else None,
        retailer_name_snapshot=shop.name if shop else "eBay",
        title_snapshot=f"{slug.title()} Blu-ray",
        url=f"https://shop.test/collections/sale/products/{slug}",
        format_code="blu_ray",
        price=Decimal(price),
        was_price=Decimal(says) if says else None,
        currency="GBP",
        discount_percent=28,
        first_seen_at_utc=now - timedelta(days=first_days_ago),
        last_seen_at_utc=now - timedelta(days=seen_days_ago),
    )
    for name, value in columns.items():
        setattr(deal, name, value)
    db.add(deal)
    await db.flush()
    return deal


async def _saw(
    db: AsyncSession,
    shop: Retailer,
    price: str,
    *,
    days_ago: int,
    slug: str = "heat",
    since_days_ago: int | None = None,
    offer: str | None = None,
) -> None:
    seen_on = utcnow().date() - timedelta(days=days_ago)
    since = days_ago if since_days_ago is None else since_days_ago
    db.add(
        SalePrice(
            retailer_id=shop.id,
            address=sale_address(f"https://shop.test/products/{slug}"),
            seen_on=seen_on,
            price=Decimal(price),
            same_price_since=utcnow().date() - timedelta(days=since),
            offer=offer,
        )
    )
    await db.flush()


async def _checked(
    db: AsyncSession, shop: Retailer, price: str, *, days_ago: int, **columns: Any
) -> None:
    """The nightly price check's own reading, from a search link with its nightly ``_sid``."""
    check = PriceCheck(
        id=uuid.uuid4(),
        retailer_id=shop.id,
        retailer_name_snapshot=shop.name,
        price=Decimal(price),
        currency="GBP",
        url=f"https://shop.test/products/heat?_pos=1&_sid={uuid.uuid4().hex[:9]}&_ss=r",
        checked_at=utcnow() - timedelta(days=days_ago),
    )
    for name, value in columns.items():
        setattr(check, name, value)
    db.add(check)
    await db.flush()


Feed = Callable[..., Any]


@pytest_asyncio.fixture
async def feed(db: AsyncSession) -> Feed:
    """The Deals feed's cards for this test's own deals, by the app's own route."""
    admin = Profile(
        id=uuid.uuid4(),
        display_name=f"AS4 admin {uuid.uuid4().hex[:6]}",
        role=UserRole.admin,
        pin_hash="test-pin-hash",
    )
    db.add(admin)
    await db.flush()

    async def override_db() -> AsyncIterator[AsyncSession]:
        yield db

    async def override_user() -> Profile:
        return admin

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = override_user

    async def ask(*mine: Deal, **query: Any) -> list[dict[str, Any]]:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            answer = await client.get("/api/v1/deals", params={"limit": 200, **query})
        assert answer.status_code == 200
        ids = {str(deal.id) for deal in mine}
        return [item for item in answer.json()["items"] if item["id"] in ids]

    return ask


def _says(item: dict[str, Any]) -> dict[str, Any]:
    """What the card says beside the price, leaving out what it does not say."""
    said = ("wasPrice", "discountPercent", "seenHigherOn", "rrp", "shopSaysWas", "samePriceSince")
    return {name: item[name] for name in said if item[name] is not None}


async def test_an_rrp_is_said_as_an_rrp_with_no_percentage(db: AsyncSession, feed: Feed) -> None:
    arrow = await _shop(db, "Arrow Video")
    deal = await _deal(db, arrow)
    [item] = await feed(deal)
    assert _says(item) == {"rrp": "24.99"}
    assert item["discountBacked"] is False


async def test_a_shops_own_was_is_its_word_until_the_app_has_seen_it(
    db: AsyncSession, feed: Feed
) -> None:
    """The badge rule. Make any shop "was" back a percentage again and this fails."""
    shop = await _shop(db)
    deal = await _deal(db, shop, says="22.00")
    [item] = await feed(deal)
    assert _says(item) == {"shopSaysWas": "22.00"}
    assert item["discountBacked"] is False
    # Seen only at tonight's price: nothing higher yet.
    await _saw(db, shop, "18.00", days_ago=0)
    [item] = await feed(deal)
    assert _says(item) == {"shopSaysWas": "22.00"}


async def test_a_percentage_is_against_the_price_the_app_saw_not_the_one_claimed(
    db: AsyncSession, feed: Feed
) -> None:
    shop = await _shop(db)
    deal = await _deal(db, shop, says="36.00")  # the shop's own claim is 50% off
    await _saw(db, shop, "24.00", days_ago=20)
    await _saw(db, shop, "20.00", days_ago=2)  # the price it came down from
    await _saw(db, shop, "18.00", days_ago=0)
    [item] = await feed(deal)
    assert _says(item) == {
        "wasPrice": "20.00",
        "discountPercent": 10,
        "seenHigherOn": (utcnow().date() - timedelta(days=2)).isoformat(),
        "shopSaysWas": "36.00",
    }
    assert item["discountBacked"] is True


async def test_an_arrow_disc_seen_dearer_is_a_saving_and_its_rrp_still_an_rrp(
    db: AsyncSession, feed: Feed
) -> None:
    arrow = await _shop(db, "Arrow Video")
    deal = await _deal(db, arrow, says="29.99")
    await _saw(db, arrow, "24.00", days_ago=3)
    [item] = await feed(deal)
    assert (item["wasPrice"], item["discountPercent"], item["rrp"]) == ("24.00", 25, "29.99")


@pytest.mark.parametrize(("days_ago", "backed"), [(28, True), (29, False)])
async def test_the_higher_price_must_have_been_seen_in_the_last_28_days(
    db: AsyncSession, feed: Feed, days_ago: int, backed: bool
) -> None:
    shop = await _shop(db)
    deal = await _deal(db, shop)
    await _saw(db, shop, "22.00", days_ago=days_ago)
    [item] = await feed(deal)
    assert (item["discountPercent"] is not None) is item["discountBacked"] is backed


async def test_the_shop_price_checks_own_readings_count_as_seen(
    db: AsyncSession, feed: Feed
) -> None:
    """The want's nightly search reads the same disc under another link (#224's Castle Freak:
    £17 on the price check, £10 on the sale page)."""
    shop = await _shop(db)
    deal = await _deal(db, shop, "10.00", says="17.00")
    await _checked(db, shop, "17.00", days_ago=5)
    [item] = await feed(deal)
    assert (item["wasPrice"], item["discountPercent"]) == ("17.00", 41)


async def test_another_films_listing_another_shop_or_another_currency_is_not_seen(
    db: AsyncSession, feed: Feed
) -> None:
    shop, other = await _shop(db), await _shop(db, "Second Sight")
    deal = await _deal(db, shop)
    await _checked(db, shop, "22.00", days_ago=5, another_film=ANOTHER_YEAR)
    await _checked(db, shop, "22.00", days_ago=5, currency="USD")
    await _saw(db, other, "22.00", days_ago=5)
    await _saw(db, shop, "22.00", days_ago=5, slug="heat-steelbook")
    [item] = await feed(deal)
    assert item["discountPercent"] is None


async def test_a_disc_back_at_full_price_does_not_back_last_nights_sale(
    db: AsyncSession, feed: Feed
) -> None:
    """A deal stays on the page two days after it was last seen. Tonight the disc reads £22
    again, which says the sale has ended, not that £18 is a saving."""
    shop = await _shop(db)
    deal = await _deal(db, shop, seen_days_ago=1)
    await _saw(db, shop, "18.00", days_ago=1)
    await _saw(db, shop, "22.00", days_ago=0)
    [item] = await feed(deal)
    assert item["discountPercent"] is None


async def test_a_penny_under_is_not_a_saving(db: AsyncSession, feed: Feed) -> None:
    """Held to the bound a shop's own "was" is held to: under 3% is rounding."""
    shop = await _shop(db)
    deal = await _deal(db, shop, "17.99")
    await _saw(db, shop, "18.00", days_ago=5)
    [item] = await feed(deal)
    assert "wasPrice" not in _says(item)


@pytest.mark.parametrize(("since", "said"), [(28, True), (27, False)])
async def test_a_price_is_said_to_stand_once_it_has_for_28_days(
    db: AsyncSession, feed: Feed, since: int, said: bool
) -> None:
    shop = await _shop(db, "Second Sight")
    deal = await _deal(db, shop, "17.99")
    await _saw(db, shop, "17.99", days_ago=0, since_days_ago=since)
    [item] = await feed(deal)
    began = (utcnow().date() - timedelta(days=since)).isoformat()
    assert item["samePriceSince"] == (began if said else None)
    assert item["shopSaysWas"] == "24.99"
    assert item["discountPercent"] is None


async def test_a_price_does_not_stand_when_the_app_read_another_since(
    db: AsyncSession, feed: Feed
) -> None:
    shop = await _shop(db)
    deal = await _deal(db, shop)
    await _saw(db, shop, "18.00", days_ago=0, since_days_ago=60)
    await _checked(db, shop, "22.00", days_ago=40)  # a night the sale page did not show it
    [item] = await feed(deal)
    assert item["samePriceSince"] is None
    # Forty days is also too long ago for that reading to back a percentage.
    assert item["discountPercent"] is None


async def test_the_multibuy_is_said_with_each_discs_share(db: AsyncSession, feed: Feed) -> None:
    arrow = await _shop(db, "Arrow Video")
    dear = await _deal(db, arrow, "18.00")
    cheap = await _deal(db, arrow, "12.00", slug="ronin")
    await _saw(db, arrow, "18.00", days_ago=1, offer="2 for £40")
    await _saw(db, arrow, "18.00", days_ago=0, offer="3 for £45")  # what it is for tonight
    await _saw(db, arrow, "12.00", days_ago=0, offer="3 for £45", slug="ronin")
    said = {
        item["id"]: (item["multibuy"], item["multibuyEach"]) for item in await feed(dear, cheap)
    }
    assert said[str(dear.id)] == ("3 for £45", "15.00")
    # £15 each is no saving on a £12 disc, so only the offer is named.
    assert said[str(cheap.id)] == ("3 for £45", None)


async def test_the_feed_is_ordered_and_filtered_by_backed_percentages_only(
    db: AsyncSession, feed: Feed
) -> None:
    shop, arrow = await _shop(db), await _shop(db, "Arrow Video")
    asks = [{"source": "Lower quartile of used asks, postage in", "price": "24.99"}]

    def ebay(percent: int, listings: int) -> dict[str, Any]:
        later = utcnow() + timedelta(days=2)
        return {
            "discount_percent": percent,
            "usual_sources": asks,
            "usual_listings": listings,
            "expires_at_utc": later,
        }

    # Claims of 90% and 60% that nothing backs, and an eBay find on too few asks (AG6).
    claimed = await _deal(db, shop, "9.00", slug="claimed", discount_percent=90, first_days_ago=4)
    rrp = await _deal(db, arrow, "8.00", slug="rrp", discount_percent=60, first_days_ago=4)
    thin = await _deal(db, None, "7.00", slug="thin", **ebay(70, 3), first_days_ago=1)
    firm = await _deal(db, None, "6.00", slug="firm", **ebay(30, 9))
    seen = await _deal(db, shop, "12.00", slug="seen", discount_percent=5, first_days_ago=4)
    await _saw(db, shop, "20.00", days_ago=3, slug="seen")  # 40%
    mine = (claimed, rrp, thin, firm, seen)

    def order(items: list[dict[str, Any]]) -> list[str]:
        return [item["title"].split()[0].lower() for item in items]

    # Backed first, largest first; then the newest, then the cheapest.
    assert order(await feed(*mine)) == ["seen", "firm", "thin", "rrp", "claimed"]
    assert order(await feed(*mine, minDiscount=25)) == ["seen", "firm"]
    assert order(await feed(*mine, minDiscount=35)) == ["seen"]
    # The eBay find's own label is AG6's still: a figure, and that it is not backed.
    [found] = [item for item in await feed(*mine) if item["title"].startswith("Thin")]
    assert (found["discountPercent"], found["discountBacked"], found["wasPrice"]) == (
        70,
        False,
        "24.99",
    )


async def test_dismissing_a_deal_answers_with_the_same_words(db: AsyncSession, feed: Feed) -> None:
    shop = await _shop(db)
    deal = await _deal(db, shop, says="36.00")
    await _saw(db, shop, "20.00", days_ago=2)
    [before] = await feed(deal)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        answer = await client.post(f"/api/v1/deals/{deal.id}/dismiss", json={"dismissed": True})
    assert answer.status_code == 200
    assert _says(answer.json()) == _says(before)


def test_the_run_and_the_window_agree() -> None:
    """A higher price last seen on day D backs a badge to D+28, and a price that has stood
    since D+1 is said to stand from D+29: never both, never neither."""
    last_high = datetime(2026, 12, 28).date()
    since = last_high + timedelta(days=1)
    for day in range(1, 60):
        today = last_high + timedelta(days=day)
        badge = today - SEEN_WINDOW <= last_high
        stands = today - since >= SEEN_WINDOW
        assert badge is not stands
