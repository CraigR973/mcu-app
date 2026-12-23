"""AP1 (#438): every page of a sale, at the shops that sell single discs, every night.

**What this proves**, over sale pages captured read-only on 22 Dec with the scraper's own
fetcher (101 Films pages 1, 2 and an empty 5; Second Sight's page 5 and an empty 6; Arrow's
two multibuy listings and an empty page): the corrected selectors read them; a page of
different discs at one price passes the guards and a banner or a repeated card still does
not; a listing is read page by page, at least five seconds apart, until it ends, repeats, or
reaches five pages; a refusal part-way keeps the pages before it and says where it stopped;
`apply-built-ins` gives a shop its listings and page plan; a short catalogued title inside a
longer listing title is not a match; and the nightly job runs the check after the prices are
saved, reporting a shop's failure without failing the night.

**What it does not:** a request from production. The Not proven line in #438 stands until
the first production run.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator, Callable
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.auth import get_current_user
from src.database import get_db
from src.main import app
from src.models.movie import Movie
from src.models.profile import Profile, UserRole
from src.models.wanted import Retailer
from src.scripts import daily_scrape
from src.services.scraping import deals_runner
from src.services.scraping.builtins import applied_scraper_config
from src.services.scraping.deals import (
    MIN_CARDS_FOR_POPULATION_CHECKS,
    DealCandidate,
    check_page_shape,
    extract_deals,
    is_flat_price_offer,
)
from src.services.scraping.deals_runner import (
    MAX_SALE_PAGES,
    SALE_PAGE_PAUSE_SECONDS,
    DealsRunSummary,
    RetailerDealsOutcome,
    match_to_film,
    own_title_words,
    page_address,
    page_plan,
    read_sale_pages,
    sale_listings,
)
from src.services.scraping.fetcher import FetchedPage, FetchError, RefusedError

FIXTURES = Path(__file__).parent / "fixtures"

FILMS_101 = "https://101-films-store.com/collections/sale"
SECOND_SIGHT = "https://secondsightfilms.co.uk/collections/sale"
ARROW_BLURAY = "https://www.arrowfilms.com/c/offers/multibuy/blu-ray/"
ARROW_UHD = "https://www.arrowfilms.com/c/offers/multibuy/uhds/"


def _page(name: str) -> str:
    return (FIXTURES / name).read_text()


CAPTURES = {
    FILMS_101: _page("101films_sale_page1.html"),
    f"{FILMS_101}?page=2": _page("101films_sale_page2.html"),
    f"{FILMS_101}?page=3": _page("101films_sale_page5_empty.html"),
    ARROW_BLURAY: _page("arrow_multibuy_bluray_page1.html"),
    f"{ARROW_BLURAY}?pageNumber=2": _page("arrow_multibuy_bluray_page2.html"),
    ARROW_UHD: _page("arrow_multibuy_uhd_page1.html"),
    f"{ARROW_UHD}?pageNumber=2": _page("arrow_multibuy_uhd_page99_empty.html"),
    SECOND_SIGHT: _page("secondsight_sale_collection.html"),
    f"{SECOND_SIGHT}?page=2": _page("secondsight_sale_page5.html"),
    f"{SECOND_SIGHT}?page=3": _page("secondsight_sale_page6_empty.html"),
}


class _Shops:
    """Stands in for the fetcher: each URL answered from ``pages``, or a 404, as a shop does
    for a page that is not there. ``pages`` may hold an exception to raise instead."""

    def __init__(self, pages: dict[str, object]) -> None:
        self.pages = pages
        self.asked: list[str] = []
        self.waits: list[float] = []

    async def fetch(self, url: str) -> FetchedPage:
        self.asked.append(url)
        answer = self.pages.get(url)
        if answer is None:
            raise FetchError("The page answered 404")
        if isinstance(answer, Exception):
            raise answer
        assert isinstance(answer, str)
        return FetchedPage(url=url, status=200, html=answer, final_url=url)

    async def pause(self, seconds: float) -> None:
        self.waits.append(seconds)


@pytest.fixture
def shops(monkeypatch: pytest.MonkeyPatch) -> Callable[[dict[str, object]], _Shops]:
    def install(pages: dict[str, object]) -> _Shops:
        fake = _Shops(pages)
        monkeypatch.setattr(deals_runner, "fetch_page", fake.fetch)
        monkeypatch.setattr(deals_runner, "_pause", fake.pause)
        return fake

    return install


def _config(name: str) -> dict[str, Any]:
    config = applied_scraper_config(name)
    assert config is not None
    return config


def _candidate(index: int, *, price: str = "18.00", was: str | None = "24.99") -> DealCandidate:
    return DealCandidate(
        title=f"Film {index} Blu-ray",
        price=Decimal(price),
        was_price=Decimal(was) if was is not None else None,
        currency="GBP",
        url=f"https://www.arrowfilms.com/p/blu-ray/film-{index}/{index}/",
        raw_price_text=f"£{price}",
        raw_was_text=f"£{was}" if was else None,
    )


# ---------------------------------------------------------------------------
# The captured pages, read with the corrected selectors
# ---------------------------------------------------------------------------


def test_arrows_multibuy_listing_reads_each_discs_price_and_rrp() -> None:
    """Arrow's "3 for £45" listing: twelve discs, each £18.00 against its own RRP. Before
    AP1 the stored address answered 404 and the "was" selector was Shopify's."""
    cards = extract_deals(
        _page("arrow_multibuy_bluray_page1.html"), _config("Arrow Video"), page_url=ARROW_BLURAY
    )

    assert len(cards) == 12
    assert (cards[0].title, cards[0].price, cards[0].was_price) == (
        "The Game Trilogy Blu-ray",
        Decimal("18.00"),
        Decimal("24.99"),
    )
    assert cards[0].url == (
        "https://www.arrowfilms.com/p/blu-ray/the-game-trilogy-blu-ray/15844400/"
    )
    assert check_page_shape(cards).ok


def test_101_films_was_price_is_read_from_its_was_span() -> None:
    """Page 1 of 22 Dec's sale: the struck-through price sits in `.was .money`, which the
    Batch 22 selector missed, so every card read as undiscounted and the page was refused."""
    cards = extract_deals(
        _page("101films_sale_page1.html"), _config("101 Films"), page_url=FILMS_101
    )

    assert len(cards) == 50
    assert sum(1 for card in cards if card.was_price is not None) == 50
    assert (cards[1].price, cards[1].was_price) == (Decimal("18.00"), Decimal("22.00"))
    assert check_page_shape(cards).ok


def test_101_films_flat_8_pound_page_is_a_sale_not_a_shared_node() -> None:
    """Page 2 is a flat £8 tier: fifty different discs at one price. Before AP1 the "same
    price" guard refused it as one node read fifty times."""
    cards = extract_deals(
        _page("101films_sale_page2.html"), _config("101 Films"), page_url=FILMS_101
    )

    assert {card.price for card in cards} == {Decimal("8.00")}
    assert len({card.title for card in cards}) == 50
    assert is_flat_price_offer(cards)
    assert check_page_shape(cards).ok


# ---------------------------------------------------------------------------
# The flat-price case, and only that case
# ---------------------------------------------------------------------------


def test_distinct_discs_at_one_price_and_one_discount_pass() -> None:
    cards = [_candidate(index) for index in range(12)]
    assert check_page_shape(cards).ok


def test_a_banner_read_as_every_cards_price_is_still_refused() -> None:
    """The same card twelve times — one title, one link — is a node read twice, whatever it
    says: both "same value" guards still fire."""
    same = [_candidate(1) for _ in range(12)]
    verdict = check_page_shape(same)

    assert not verdict.ok
    assert any("same 28% discount" in reason for reason in verdict.reasons)
    assert any("same price" in reason for reason in verdict.reasons)


def test_one_link_shared_by_every_card_is_still_refused() -> None:
    shared = [
        DealCandidate(**{**_candidate(index).__dict__, "url": "https://www.arrowfilms.com/sale/"})
        for index in range(12)
    ]
    assert not is_flat_price_offer(shared)
    assert not check_page_shape(shared).ok


def test_too_few_was_prices_is_not_a_flat_offer() -> None:
    """One price on every card and almost no "was" price is a price list, or a price
    selector reading one node: refused as before."""
    few = MIN_CARDS_FOR_POPULATION_CHECKS - 1
    cards = [_candidate(i, was="24.99" if i < few else None) for i in range(12)]

    assert not is_flat_price_offer(cards)
    assert not check_page_shape(cards).ok


def test_a_page_with_no_was_price_is_refused_as_before() -> None:
    verdict = check_page_shape([_candidate(index, was=None) for index in range(12)])
    assert not verdict.ok
    assert any("no card on the page has a 'was' price" in r for r in verdict.reasons)


# ---------------------------------------------------------------------------
# Which pages
# ---------------------------------------------------------------------------


def test_a_later_page_takes_the_shops_page_parameter() -> None:
    assert page_address(FILMS_101, "page", 1) == FILMS_101
    assert page_address(FILMS_101, "page", 3) == f"{FILMS_101}?page=3"
    assert page_address(ARROW_UHD, "pageNumber", 2) == f"{ARROW_UHD}?pageNumber=2"
    # A listing with its own query keeps it, and an old page number is replaced.
    assert (
        page_address("https://x.example/sale?sort=price&page=9", "page", 2)
        == "https://x.example/sale?sort=price&page=2"
    )


def test_the_page_plan_is_one_page_without_a_parameter_and_never_more_than_five() -> None:
    assert page_plan({}) == (None, 1)
    assert page_plan({"pages": {"max": 3}}) == (None, 1)
    assert page_plan({"pages": {"param": "page", "max": 3}}) == ("page", 3)
    assert page_plan({"pages": {"param": "page", "max": 40}}) == ("page", MAX_SALE_PAGES)


def test_each_built_in_shop_reads_the_pages_ap1_set() -> None:
    assert page_plan(_config("101 Films")) == ("page", 5)
    assert page_plan(_config("Second Sight")) == ("page", 5)
    assert page_plan(_config("Arrow Video")) == ("pageNumber", 5)
    assert page_plan(_config("Powerhouse Films")) == (None, 1)


def test_a_shop_with_listings_reads_them_and_one_without_reads_its_sale_page() -> None:
    arrow = Retailer(
        name="Arrow Video", deals_url=ARROW_BLURAY, scraper_config=_config("Arrow Video")
    )
    plain = Retailer(name="Second Sight", deals_url=SECOND_SIGHT, scraper_config={})

    assert sale_listings(arrow) == [ARROW_BLURAY, ARROW_UHD]
    assert sale_listings(plain) == [SECOND_SIGHT]


# ---------------------------------------------------------------------------
# Reading a sale page by page
# ---------------------------------------------------------------------------


async def test_a_listing_is_read_until_a_page_has_no_cards(shops: Any) -> None:
    fake = shops(CAPTURES)

    read = await read_sale_pages("101 Films", [FILMS_101], _config("101 Films"))

    assert [page.number for page in read.pages] == [1, 2]
    assert read.found == 100
    assert read.stop_reason is None
    assert fake.asked == [FILMS_101, f"{FILMS_101}?page=2", f"{FILMS_101}?page=3"]
    assert fake.waits == [SALE_PAGE_PAUSE_SECONDS] * 2, "five seconds between requests"


async def test_arrows_two_listings_are_each_read_until_they_end(shops: Any) -> None:
    """Blu-ray: pages 1-2, then a 404 ends it. 4K: page 1, then a page with no cards."""
    fake = shops(CAPTURES)

    read = await read_sale_pages("Arrow Video", [ARROW_BLURAY, ARROW_UHD], _config("Arrow Video"))

    assert [(page.listing, page.number) for page in read.pages] == [
        (ARROW_BLURAY, 1),
        (ARROW_BLURAY, 2),
        (ARROW_UHD, 1),
    ]
    assert read.found == 36
    assert read.stop_reason is None
    assert len(fake.asked) == 5
    assert fake.waits == [SALE_PAGE_PAUSE_SECONDS] * 4


async def test_a_shop_answering_every_later_page_with_the_same_one_stops(shops: Any) -> None:
    page_one = CAPTURES[FILMS_101]
    fake = shops({FILMS_101: page_one, f"{FILMS_101}?page=2": page_one})

    read = await read_sale_pages("101 Films", [FILMS_101], _config("101 Films"))

    assert [page.number for page in read.pages] == [1]
    assert read.found == 50
    assert len(fake.asked) == 2


async def test_no_listing_is_read_past_five_pages(shops: Any) -> None:
    """Every page new, and the sixth is never asked for."""
    config = {**_config("Arrow Video"), "pages": {"param": "pageNumber", "max": 5}}
    pages: dict[str, object] = {}
    for number in range(1, 8):
        cards = "".join(
            '<div data-testid="product-item">'
            f'<a data-testid="product-title" href="/p/blu-ray/f{number}-{i}/{number}{i}/">'
            f"Film {number}-{i} Blu-ray</a>"
            '<div data-testid="product-price"><span class="product-variant-price">'
            f"£{10 + i}.00</span>"
            f'<span data-product-price="rrp">£{30 + i}.00</span></div></div>'
            for i in range(6)
        )
        pages[page_address(ARROW_BLURAY, "pageNumber", number)] = (
            f"<html><body>{cards}</body></html>"
        )
    fake = shops(pages)

    read = await read_sale_pages("Arrow Video", [ARROW_BLURAY], config)

    assert len(read.pages) == 5
    assert read.found == 30
    assert fake.asked[-1] == f"{ARROW_BLURAY}?pageNumber=5"


@pytest.mark.parametrize(
    ("refusal", "said"),
    [
        (FetchError("The page answered 403"), "The page answered 403"),
        (RefusedError(429, retry_after=None, evidence=""), "The page answered 429"),
    ],
)
async def test_a_refusal_on_page_3_keeps_pages_1_and_2_and_says_so(
    shops: Any, refusal: Exception, said: str
) -> None:
    pages: dict[str, object] = {**CAPTURES, f"{FILMS_101}?page=3": refusal}
    shops(pages)

    read = await read_sale_pages("101 Films", [FILMS_101], _config("101 Films"))

    assert [page.number for page in read.pages] == [1, 2]
    assert read.found == 100
    assert read.stop_reason is not None
    assert read.stop_reason.startswith("Page 3 could not be read")
    assert said in read.stop_reason
    assert read.stop_reason.endswith("the pages before it were kept.")


def _arrow_cards(prefix: str, count: int, *, same: bool = False) -> str:
    """Arrow-shaped cards: ``count`` different discs, or one disc ``count`` times."""
    return "".join(
        '<div data-testid="product-item">'
        f'<a data-testid="product-title" href="/p/blu-ray/{prefix}-{0 if same else i}/1/">'
        f"{prefix} {0 if same else i} Blu-ray</a>"
        '<div data-testid="product-price"><span class="product-variant-price">'
        f"£{10 if same else 10 + i}.00</span>"
        f'<span data-product-price="rrp">£{20 if same else 30 + i}.00</span></div></div>'
        for i in range(count)
    )


async def test_a_later_page_refused_by_the_guards_keeps_the_pages_before_it(shops: Any) -> None:
    """Page 2 is one card read eight times: page 1's deals stay, and the line says why."""
    shops(
        {
            ARROW_BLURAY: f"<html><body>{_arrow_cards('Good', 8)}</body></html>",
            f"{ARROW_BLURAY}?pageNumber=2": f"<html><body>{_arrow_cards('Same', 8, same=True)}"
            "</body></html>",
        }
    )

    read = await read_sale_pages("Arrow Video", [ARROW_BLURAY], _config("Arrow Video"))

    assert [page.number for page in read.pages] == [1]
    assert read.found == 8
    assert read.stop_reason is not None
    assert read.stop_reason.startswith("Page 2 was refused (every one of 8 cards shows the same")


async def test_a_later_full_price_page_is_read_as_undiscounted_not_refused(shops: Any) -> None:
    """Second Sight's sale collection on 22 Dec: one discount on page 1, full-price discs on
    the later pages. The first page proved the "was" selector, so a later page with no "was"
    price is the sale's full-price end, counted as not discounted. On page 1 it is still a
    refusal (`test_a_page_with_no_was_price_is_refused_as_before`)."""
    shops(CAPTURES)

    read = await read_sale_pages("Second Sight", [SECOND_SIGHT], _config("Second Sight"))

    assert [page.number for page in read.pages] == [1, 2]
    assert read.found == 31
    assert read.stop_reason is None


async def test_a_first_page_that_fails_reads_nothing_as_before(shops: Any) -> None:
    shops({})

    read = await read_sale_pages(
        "Arrow Video", ["https://www.arrowfilms.com/collections/sale"], _config("Arrow Video")
    )

    assert read.pages == []
    assert read.error == "The page answered 404"


async def test_a_later_listing_names_its_address_when_it_stops(shops: Any) -> None:
    pages: dict[str, object] = {**CAPTURES, ARROW_UHD: FetchError("The page answered 503")}
    shops(pages)

    read = await read_sale_pages("Arrow Video", [ARROW_BLURAY, ARROW_UHD], _config("Arrow Video"))

    assert read.found == 24
    assert read.stop_reason == (
        "Page 1 of /c/offers/multibuy/uhds/ could not be read (The page answered 503); "
        "the pages before it were kept."
    )


# ---------------------------------------------------------------------------
# A short title inside a longer one
# ---------------------------------------------------------------------------


def test_a_listings_own_title_ends_at_its_first_bracket_or_spaced_dash() -> None:
    assert own_title_words("In The Name Of The King (2007) (Blu-ray)") == {"name", "king"}
    assert own_title_words("Spectre - 4K Ultra HD (Includes 2D Blu-ray)") == {"spectre"}
    assert own_title_words("Spaceballs Limited Edition 4K UHD") == {"spaceballs"}
    assert own_title_words("Blade Runner: The Final Cut 4K") == {"blade", "runner"}


@pytest_asyncio.fixture
async def db(db_conn: AsyncConnection) -> AsyncIterator[AsyncSession]:
    session = AsyncSession(
        bind=db_conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )
    try:
        yield session
    finally:
        await session.close()


async def _film(db: AsyncSession, title: str, year: int | None = None) -> Movie:
    film = Movie(
        id=uuid.uuid4(),
        tmdb_id=None,
        title=title,
        original_title=title,
        year=year,
        media_type="film",
    )
    db.add(film)
    await db.flush()
    return film


async def test_a_catalogued_short_title_inside_a_longer_listing_is_not_its_film(
    db: AsyncSession,
) -> None:
    """101 Films' page of 22 Dec: "In The Name Of The King" matched the catalogued "The
    King", which would have skipped it as already owned."""
    await _film(db, "The King")
    await _film(db, "Alien", 1979)

    assert await match_to_film(db, "In The Name Of The King (2007) (Blu-ray)") is None
    assert await match_to_film(db, "Alien: Covenant 4K UHD") is None


async def test_a_listing_with_only_the_shops_words_added_still_matches(db: AsyncSession) -> None:
    spaceballs = await _film(db, "Spaceballs", 1987)
    king = await _film(db, "The King")
    lambs = await _film(db, "The Silence of the Lambs", 1991)

    assert await match_to_film(db, "Spaceballs Limited Edition 4K UHD") is spaceballs
    assert await match_to_film(db, "The King (Blu-ray)") is king
    assert await match_to_film(db, "The Silence of the Lambs 4K UHD") is lambs


# ---------------------------------------------------------------------------
# Through the route, as the button and the nightly job run it
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture(autouse=True)
async def _clear_overrides() -> AsyncIterator[None]:
    yield
    app.dependency_overrides.clear()


async def _admin(db: AsyncSession) -> AsyncClient:
    person = Profile(
        id=uuid.uuid4(),
        display_name=f"admin {uuid.uuid4().hex[:6]}",
        role=UserRole.admin,
        pin_hash="test-pin-hash",
    )
    db.add(person)
    await db.flush()
    person_id = person.id

    async def override_db() -> AsyncIterator[AsyncSession]:
        yield db

    async def override_user() -> Profile:
        fresh = await db.get(Profile, person_id)
        assert fresh is not None
        return fresh

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = override_user
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


async def test_the_check_reads_every_page_of_the_three_shops(db: AsyncSession, shops: Any) -> None:
    """Seeded as Batch 18 seeds them, given AP1's config by `apply-built-ins`, then checked."""
    for name, base in (
        ("101 Films", "https://101-films-store.com"),
        ("Arrow Video", "https://www.arrowfilms.com"),
        ("Second Sight", "https://secondsightfilms.co.uk"),
    ):
        db.add(
            Retailer(
                id=uuid.uuid4(),
                name=name,
                base_url=base,
                scraper_type="built_in",
                scraper_config={},
                enabled=True,
                currency="GBP",
            )
        )
    await db.flush()
    fake = shops(CAPTURES)

    async with await _admin(db) as client:
        assert (await client.post("/api/v1/scrapers/apply-built-ins")).status_code == 200
        body = (await client.post("/api/v1/deals/scrape")).json()

    lines = {outcome["retailer"]: outcome for outcome in body["outcomes"]}
    assert {name: (o["pagesRead"], o["found"], o["stopReason"]) for name, o in lines.items()} == {
        "101 Films": (2, 100, None),
        "Arrow Video": (3, 36, None),
        "Second Sight": (2, 31, None),
    }
    assert body["retailersWithDeals"] == 3
    # Arrow: one card has no price. 101 Films keeps all 100: its two cards titled "(Dual
    # Format)" and "(BLU)" were refused as merchandise until #443 read them as Blu-rays.
    assert (lines["101 Films"]["kept"], lines["Arrow Video"]["kept"]) == (100, 35)
    assert lines["Second Sight"]["kept"] == 1
    assert body["written"] == 136
    assert ARROW_UHD in fake.asked


# ---------------------------------------------------------------------------
# Every night, inside the daily scrape job
# ---------------------------------------------------------------------------


def _deals(*outcomes: RetailerDealsOutcome) -> DealsRunSummary:
    summary = DealsRunSummary(started_at_utc=None)  # type: ignore[arg-type]
    summary.outcomes.extend(outcomes)
    return summary


def test_a_shops_sale_page_failing_does_not_fail_the_night(
    capsys: pytest.CaptureFixture[str],
) -> None:
    kept = RetailerDealsOutcome(retailer="Arrow Video", ok=True, found=36, kept=35, pages_read=3)
    stopped = RetailerDealsOutcome(
        retailer="101 Films",
        ok=True,
        found=50,
        kept=49,
        pages_read=1,
        stop_reason=(
            "Page 2 could not be read (The page answered 403); the pages before it were kept."
        ),
    )
    failed = RetailerDealsOutcome(retailer="Powerhouse Films", ok=False, error="no product cards")

    assert daily_scrape.report_deals(_deals(kept, stopped, failed), None) == 0

    out = capsys.readouterr().out
    assert "Arrow Video: 3 pages, 36 found, 35 kept" in out
    assert "101 Films: 1 pages, 50 found, 49 kept — Page 2 could not be read" in out
    assert "Powerhouse Films: no product cards" in out


def test_the_check_itself_breaking_fails_the_night(capsys: pytest.CaptureFixture[str]) -> None:
    assert daily_scrape.report_deals(None, "connection reset") == 1
    assert "sale pages:    failed — connection reset" in capsys.readouterr().err


async def test_the_nightly_check_runs_after_the_prices_and_a_crash_is_caught(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []

    async def no_sleep(seconds: float) -> None:
        calls.append(f"sleep {seconds}")

    async def broken(db: object, *, dry_run: bool) -> DealsRunSummary:
        calls.append(f"deals dry_run={dry_run}")
        raise RuntimeError("the database went away")

    class _Db:
        async def rollback(self) -> None:
            calls.append("rollback")

    monkeypatch.setattr(daily_scrape.asyncio, "sleep", no_sleep)
    monkeypatch.setattr(daily_scrape, "run_deals_scrape", broken)

    deals, error = await daily_scrape._sale_pages(_Db(), dry_run=False)  # type: ignore[arg-type]

    assert (deals, error) == (None, "the database went away")
    assert calls == [f"sleep {SALE_PAGE_PAUSE_SECONDS}", "deals dry_run=False", "rollback"]


def test_the_job_checks_the_sale_pages_after_committing_the_prices() -> None:
    """Ordering is the point: the price night is saved before the sale pages are asked for,
    so a sale page breaking cannot cost the night's prices."""
    import inspect

    source = inspect.getsource(daily_scrape._run)
    assert source.index("await db.commit()") < source.index("await _sale_pages(")
