"""AS2 (DS57-01, MK61-04): the nightly sale check says when it stops.

**What this proves.** The 03:00 job beats the sale check's own heartbeat *after* the check has
run, with each shop's night (kept, found, pages, the page limit, empty nights in a row), and
counts the check breaking as its failure; the sale check is a scheduled thing the daily check
watches. A daily row per sale shop fails when a shop that kept deals in the last week kept
none for two nights running, and not for one night or for a shop with no sale all week. The
freshness check's shop half compares the page against the last sale run, and fires for a shop
deal. A listing read to its page limit with new cards still coming says "Stopped at the 5-page
limit; the sale may be longer"; one that ended, or a shop with one page, does not.

**What it does not:** a request to a real shop or a run against the live database. The first
production beat is the 03:00 run of 26 Dec.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.models.deal import Deal
from src.models.health import HealthCheck, JobHeartbeat
from src.models.wanted import Retailer
from src.scripts import daily_scrape
from src.services import health_checks, heartbeat
from src.services.scraping import deals_runner
from src.services.scraping.builtins import applied_scraper_config
from src.services.scraping.deals_runner import (
    NO_DEALS_URL,
    DealsRunSummary,
    RetailerDealsOutcome,
    nightly_detail,
    nightly_outcome,
    page_address,
    read_sale_pages,
)
from src.services.scraping.fetcher import FetchedPage, FetchError

NOW = datetime(2026, 12, 27, 8, 0)
LISTING = "https://www.arrowfilms.com/c/offers/multibuy/blu-ray/"
SECOND = "https://www.arrowfilms.com/c/offers/multibuy/uhds/"


# ---------------------------------------------------------------------------
# The page limit (MK61-04)
# ---------------------------------------------------------------------------


class _Shop:
    def __init__(self, pages: dict[str, object]) -> None:
        self.pages = pages
        self.asked: list[str] = []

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
        return None


@pytest.fixture
def shop(monkeypatch: pytest.MonkeyPatch) -> Callable[[dict[str, object]], _Shop]:
    def install(pages: dict[str, object]) -> _Shop:
        fake = _Shop(pages)
        monkeypatch.setattr(deals_runner, "fetch_page", fake.fetch)
        monkeypatch.setattr(deals_runner, "_pause", fake.pause)
        return fake

    return install


def _arrow_page(prefix: str, count: int = 6) -> str:
    """An Arrow-shaped page of ``count`` different discounted discs."""
    cards = "".join(
        '<div data-testid="product-item">'
        f'<a data-testid="product-title" href="/p/blu-ray/{prefix}-{i}/{i}/">'
        f"{prefix} Film {i} Blu-ray</a>"
        '<div data-testid="product-price"><span class="product-variant-price">'
        f"£{10 + i}.00</span>"
        f'<span data-product-price="rrp">£{30 + i}.00</span></div></div>'
        for i in range(count)
    )
    return f"<html><body>{cards}</body></html>"


def _listing(url: str, pages: int, prefix: str) -> dict[str, object]:
    return {
        page_address(url, "pageNumber", number): _arrow_page(f"{prefix}{number}")
        for number in range(1, pages + 1)
    }


def _arrow_config() -> dict[str, Any]:
    config = applied_scraper_config("Arrow Video")
    assert config is not None
    return config


async def test_a_listing_still_giving_new_cards_at_the_limit_says_the_sale_may_be_longer(
    shop: Any,
) -> None:
    fake = shop(_listing(LISTING, 7, "a"))

    read = await read_sale_pages("Arrow Video", [LISTING], _arrow_config())

    assert len(read.pages) == 5
    assert read.capped
    assert read.stop_reason == "Stopped at the 5-page limit; the sale may be longer."
    assert fake.asked[-1] == f"{LISTING}?pageNumber=5", "the limit itself is unchanged (#438)"


async def test_a_listing_that_ends_at_the_limit_or_before_it_says_nothing(shop: Any) -> None:
    shop(_listing(LISTING, 4, "a"))

    read = await read_sale_pages("Arrow Video", [LISTING], _arrow_config())

    assert len(read.pages) == 4
    assert not read.capped
    assert read.stop_reason is None


async def test_a_last_page_repeating_the_one_before_is_the_end_not_the_limit(shop: Any) -> None:
    pages = _listing(LISTING, 4, "a")
    pages[f"{LISTING}?pageNumber=5"] = pages[f"{LISTING}?pageNumber=4"]
    shop(pages)

    read = await read_sale_pages("Arrow Video", [LISTING], _arrow_config())

    assert len(read.pages) == 4
    assert not read.capped


async def test_a_shop_with_one_page_has_no_limit_to_reach(shop: Any) -> None:
    config = {key: value for key, value in _arrow_config().items() if key != "pages"}
    shop({LISTING: _arrow_page("one")})

    read = await read_sale_pages("Arrow Video", [LISTING], config)

    assert len(read.pages) == 1
    assert not read.capped
    assert read.stop_reason is None


async def test_two_listings_at_the_limit_are_both_named(shop: Any) -> None:
    shop({**_listing(LISTING, 6, "a"), **_listing(SECOND, 6, "b")})

    read = await read_sale_pages("Arrow Video", [LISTING, SECOND], _arrow_config())

    assert len(read.pages) == 10
    assert read.found == 60
    assert read.stop_reason == (
        "Stopped at the 5-page limit on /c/offers/multibuy/blu-ray/ and "
        "/c/offers/multibuy/uhds/; the sale may be longer."
    )


async def test_a_later_listing_stopping_early_keeps_the_limit_in_view(shop: Any) -> None:
    pages = {**_listing(LISTING, 6, "a"), **_listing(SECOND, 1, "b")}
    pages[f"{SECOND}?pageNumber=2"] = FetchError("The page answered 503")
    shop(pages)

    read = await read_sale_pages("Arrow Video", [LISTING, SECOND], _arrow_config())

    assert read.capped
    assert read.stop_reason == (
        "Page 2 of /c/offers/multibuy/uhds/ could not be read (The page answered 503); the "
        "pages before it were kept. Stopped at the 5-page limit on "
        "/c/offers/multibuy/blu-ray/; the sale may be longer."
    )


# ---------------------------------------------------------------------------
# The sale check's own heartbeat: what it carries
# ---------------------------------------------------------------------------

ARROW_ID = uuid.uuid4()
FILMS_ID = uuid.uuid4()
PLAIN_ID = uuid.uuid4()


def _summary(*outcomes: RetailerDealsOutcome) -> DealsRunSummary:
    summary = DealsRunSummary(started_at_utc=datetime(2026, 12, 26, 3, 1))
    summary.outcomes.extend(outcomes)
    return summary


def _arrow(kept: int, *, capped: bool = False) -> RetailerDealsOutcome:
    return RetailerDealsOutcome(
        retailer="Arrow Video",
        retailer_id=ARROW_ID,
        ok=True,
        found=120,
        kept=kept,
        pages_read=10,
        capped=capped,
    )


def _films(kept: int, *, ok: bool = True) -> RetailerDealsOutcome:
    return RetailerDealsOutcome(
        retailer="101 Films",
        retailer_id=FILMS_ID,
        ok=ok,
        found=150 if ok else 0,
        kept=kept,
        pages_read=4 if ok else 0,
        error=None if ok else "The page answered 404",
    )


def test_each_sale_shops_night_is_counted_and_a_shop_with_no_sale_page_is_left_out() -> None:
    plain = RetailerDealsOutcome(
        retailer="Zavvi", retailer_id=PLAIN_ID, ok=False, error=NO_DEALS_URL
    )

    detail = nightly_detail(_summary(_arrow(108, capped=True), _films(0, ok=False), plain), None)

    assert detail["startedUtc"] == "2026-12-26T03:01:00"
    assert detail["capped"] == 1
    assert detail["shops"] == {
        str(ARROW_ID): {
            "name": "Arrow Video",
            "kept": 108,
            "found": 120,
            "pages": 10,
            "read": True,
            "capped": True,
            "nightsWithout": 0,
        },
        str(FILMS_ID): {
            "name": "101 Films",
            "kept": 0,
            "found": 0,
            "pages": 0,
            "read": False,
            "capped": False,
            "nightsWithout": 1,
        },
    }


def test_empty_nights_carry_from_the_last_beat_and_a_kept_deal_resets_them() -> None:
    first = nightly_detail(_summary(_arrow(0), _films(0)), None)
    second = nightly_detail(_summary(_arrow(0), _films(40)), first)
    third = nightly_detail(_summary(_arrow(0), _films(0)), second)

    assert [d["shops"][str(ARROW_ID)]["nightsWithout"] for d in (first, second, third)] == [
        1,
        2,
        3,
    ]
    assert [d["shops"][str(FILMS_ID)]["nightsWithout"] for d in (first, second, third)] == [
        1,
        0,
        1,
    ]


def test_a_run_that_broke_leaves_each_shops_count_and_the_last_runs_start_alone() -> None:
    before = nightly_detail(_summary(_arrow(0), _films(40)), None)

    after = nightly_detail(None, before)

    assert after["shops"] == before["shops"]
    assert after["startedUtc"] == before["startedUtc"]


def test_the_outcome_counts_the_shops_at_the_limit_and_never_carries_the_error() -> None:
    assert nightly_outcome(_summary(_arrow(108, capped=True), _films(150)), None) == (
        "ran, 258 deals from 2 shops, 1 shop at the page limit"
    )
    assert nightly_outcome(_summary(_films(150)), None) == "ran, 150 deals from 1 shops"
    assert (
        nightly_outcome(None, "password authentication failed for user x at db.example")
        == "failed, the check itself broke"
    )


# ---------------------------------------------------------------------------
# The 03:00 job beats the sale check after it runs
# ---------------------------------------------------------------------------


class _Engine:
    async def dispose(self) -> None:
        return None


class _Db:
    def __init__(self, calls: list[str]) -> None:
        self.calls = calls

    async def __aenter__(self) -> _Db:
        return self

    async def __aexit__(self, *exc: object) -> None:
        return None

    async def commit(self) -> None:
        self.calls.append("commit")

    async def rollback(self) -> None:
        self.calls.append("rollback")

    async def get(self, model: object, key: str) -> None:
        return None


@pytest.fixture
def job(monkeypatch: pytest.MonkeyPatch) -> Callable[..., Any]:
    """Runs the 03:00 job's ``_run`` with the database, the shops and the price night faked,
    recording each step and each heartbeat in order."""

    def install(deals: Callable[[], DealsRunSummary]) -> tuple[list[str], list[dict[str, Any]]]:
        calls: list[str] = []
        beats: list[dict[str, Any]] = []

        @asynccontextmanager
        async def sender() -> AsyncIterator[None]:
            yield None

        async def scrape(db: object, **kwargs: object) -> object:
            calls.append("prices")
            return SimpleNamespace(scrape=SimpleNamespace(outcomes=[]))

        async def sale_check(db: object, *, dry_run: bool) -> DealsRunSummary:
            calls.append("sale check")
            return deals()

        async def beat(db: object, job: str, outcome: str, **kwargs: Any) -> None:
            calls.append(f"beat {job}")
            beats.append({"job": job, "outcome": outcome, **kwargs})

        async def no_sleep(seconds: float) -> None:
            return None

        monkeypatch.setattr(daily_scrape, "create_async_engine", lambda *a, **k: _Engine())
        monkeypatch.setattr(daily_scrape, "AsyncSession", lambda *a, **k: _Db(calls))
        monkeypatch.setattr(daily_scrape, "push_sender", sender)
        monkeypatch.setattr(daily_scrape, "run_daily_scrape", scrape)
        monkeypatch.setattr(daily_scrape, "run_deals_scrape", sale_check)
        monkeypatch.setattr(daily_scrape.asyncio, "sleep", no_sleep)
        monkeypatch.setattr(daily_scrape, "report", lambda summary, *, dry_run: 0)
        monkeypatch.setattr(heartbeat, "beat", beat)
        return calls, beats

    return install


async def test_the_sale_check_beats_after_it_has_run_with_each_shops_counts(job: Any) -> None:
    calls, beats = job(lambda: _summary(_arrow(108, capped=True), _films(150)))

    assert await daily_scrape._run(dry_run=False, retention_days=30) == 0

    assert calls.index("sale check") < calls.index(f"beat {heartbeat.SALES}")
    sale = next(b for b in beats if b["job"] == heartbeat.SALES)
    assert sale["failures"] == 0
    assert sale["outcome"] == "ran, 258 deals from 2 shops, 1 shop at the page limit"
    kept = {shop["name"]: shop["kept"] for shop in sale["detail"]["shops"].values()}
    assert kept == {"Arrow Video": 108, "101 Films": 150}


async def test_a_sale_check_that_breaks_is_its_beats_failure(job: Any) -> None:
    def broken() -> DealsRunSummary:
        raise RuntimeError("connection to server at db.example failed")

    calls, beats = job(broken)

    assert await daily_scrape._run(dry_run=False, retention_days=30) == 1

    sale = next(b for b in beats if b["job"] == heartbeat.SALES)
    assert sale["failures"] == 1
    assert sale["outcome"] == "failed, the check itself broke"
    assert "db.example" not in str(sale)
    assert calls[-1] == f"beat {heartbeat.SALES}"


async def test_a_dry_run_beats_nothing(job: Any) -> None:
    calls, beats = job(lambda: _summary(_arrow(108)))

    await daily_scrape._run(dry_run=True, retention_days=30)

    assert beats == []
    assert "sale check" in calls


def test_the_sale_check_is_a_scheduled_thing_inside_the_03_00_job() -> None:
    thing = heartbeat.BY_JOB[heartbeat.SALES]
    assert thing.schedule == "inside:cron-scrape"
    assert thing.cadence == timedelta(hours=26)
    assert thing.key == "job:sale-check"


# ---------------------------------------------------------------------------
# The daily check: a row per sale shop, and the freshness check's shop half
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def db(db_conn: AsyncConnection) -> AsyncIterator[AsyncSession]:
    session = AsyncSession(
        bind=db_conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )
    for model in (JobHeartbeat, HealthCheck, Deal):
        await session.execute(delete(model))
    await session.flush()
    try:
        yield session
    finally:
        await session.close()


async def _sale_shop(
    db: AsyncSession, name: str, *, deals_url: str | None = "https://shop.example/sale"
) -> Retailer:
    shop = Retailer(
        id=uuid.uuid4(),
        name=f"{name} {uuid.uuid4().hex[:6]}",
        base_url="https://shop.example",
        deals_url=deals_url,
        scraper_type="built_in",
        scraper_config={},
        enabled=True,
        currency="GBP",
    )
    db.add(shop)
    await db.flush()
    return shop


async def _deal(db: AsyncSession, shop: Retailer, seen: datetime) -> None:
    db.add(
        Deal(
            id=uuid.uuid4(),
            retailer_id=shop.id,
            retailer_name_snapshot=shop.name,
            title_snapshot="A disc on sale",
            url=f"https://shop.example/p/{uuid.uuid4().hex}",
            price=Decimal("10.00"),
            was_price=Decimal("20.00"),
            currency="GBP",
            first_seen_at_utc=seen,
            last_seen_at_utc=seen,
        )
    )
    await db.flush()


async def _sale_beat(
    db: AsyncSession, started: datetime, shops: dict[Retailer, dict[str, Any]]
) -> None:
    await heartbeat.beat(
        db,
        heartbeat.SALES,
        "ran",
        failures=0,
        detail={
            "startedUtc": started.isoformat(),
            "shops": {str(shop.id): {"name": shop.name, **night} for shop, night in shops.items()},
        },
        now=started + timedelta(minutes=2),
    )


async def test_a_shop_that_kept_deals_last_week_and_none_for_two_nights_is_named(
    db: AsyncSession,
) -> None:
    arrow = await _sale_shop(db, "Arrow")
    await _deal(db, arrow, NOW - timedelta(days=2, hours=5))
    await _sale_beat(
        db,
        NOW - timedelta(hours=5),
        {arrow: {"kept": 0, "found": 0, "read": False, "nightsWithout": 2}},
    )

    found = dict(await health_checks.check_sale_shops(db, NOW))

    assert found[f"sale:{arrow.id}"] == (
        f"{arrow.name}'s sale page has given no deals for 2 nights running, so Deals shows none "
        "from it; it last gave some on 25 Dec. Last night its sale page could not be read."
    )


async def test_one_empty_night_is_not_named(db: AsyncSession) -> None:
    arrow = await _sale_shop(db, "Arrow")
    await _deal(db, arrow, NOW - timedelta(days=1, hours=5))
    await _sale_beat(
        db,
        NOW - timedelta(hours=5),
        {arrow: {"kept": 0, "found": 12, "read": True, "nightsWithout": 1}},
    )

    assert dict(await health_checks.check_sale_shops(db, NOW))[f"sale:{arrow.id}"] is None


async def test_a_shop_with_no_deals_all_week_is_not_named(db: AsyncSession) -> None:
    """Powerhouse's sale page has had no sale: two empty nights there are its usual."""
    quiet = await _sale_shop(db, "Powerhouse")
    await _deal(db, quiet, NOW - timedelta(days=9))
    await _sale_beat(
        db,
        NOW - timedelta(hours=5),
        {quiet: {"kept": 0, "found": 0, "read": False, "nightsWithout": 9}},
    )
    never = await _sale_shop(db, "Never")

    found = dict(await health_checks.check_sale_shops(db, NOW))

    assert found[f"sale:{quiet.id}"] is None
    assert found[f"sale:{never.id}"] is None


async def test_a_shop_found_cards_and_kept_none_says_so(db: AsyncSession) -> None:
    films = await _sale_shop(db, "101 Films")
    await _deal(db, films, NOW - timedelta(days=4))
    await _sale_beat(
        db,
        NOW - timedelta(hours=5),
        {films: {"kept": 0, "found": 50, "read": True, "nightsWithout": 3}},
    )

    message = dict(await health_checks.check_sale_shops(db, NOW))[f"sale:{films.id}"]

    assert message is not None
    assert "no deals for 3 nights running" in message
    assert message.endswith("Last night it found 50 cards and kept none.")


async def test_only_switched_on_shops_with_a_sale_page_get_a_row(db: AsyncSession) -> None:
    sale = await _sale_shop(db, "Sale")
    plain = await _sale_shop(db, "Plain", deals_url=None)
    off = await _sale_shop(db, "Off")
    off.enabled = False
    await db.flush()

    keys = {key for key, _ in await health_checks.check_sale_shops(db, NOW)}

    assert f"sale:{sale.id}" in keys
    assert f"sale:{plain.id}" not in keys
    assert f"sale:{off.id}" not in keys


async def test_the_daily_check_records_the_shops_row(db: AsyncSession) -> None:
    arrow = await _sale_shop(db, "Arrow")
    await _deal(db, arrow, NOW - timedelta(days=3))
    await _sale_beat(
        db,
        NOW - timedelta(hours=5),
        {arrow: {"kept": 0, "found": 0, "read": False, "nightsWithout": 2}},
    )

    keys = {key: message for key, message in await health_checks.evaluate(db, NOW)}

    assert keys[f"sale:{arrow.id}"] is not None
    assert not any(key.startswith(health_checks.FAILED_CHECK_PREFIX) for key in keys)


async def test_shop_deals_the_last_sale_run_did_not_see_are_named(db: AsyncSession) -> None:
    """The computed case of DS57-01: the run happened and refreshed none of the page's shop
    deals. Before AS2 the shop half could not fire: a shop deal on the page is under two days
    old by definition."""
    arrow = await _sale_shop(db, "Arrow")
    for _ in range(3):
        await _deal(db, arrow, NOW - timedelta(days=1, hours=5))
    await _sale_beat(
        db,
        NOW - timedelta(hours=5),
        {arrow: {"kept": 0, "found": 0, "read": False, "nightsWithout": 1}},
    )

    assert await health_checks.check_deal_freshness(db, NOW) == [
        (
            "deals:freshness",
            "3 shop deals on the page were not seen by the last sale check (27 Dec, 03:00 UTC); "
            "they leave Deals two days after they were last seen.",
        )
    ]


async def test_a_rotating_sale_is_not_stale(db: AsyncSession) -> None:
    """Arrow's multibuy on 24 Dec: 31 discs seen the night before and not last night, while
    the rest were. The run refreshed the feed; the unseen ones leave on their own."""
    arrow = await _sale_shop(db, "Arrow")
    await _deal(db, arrow, NOW - timedelta(days=1, hours=5))
    await _deal(db, arrow, NOW - timedelta(hours=5) + timedelta(minutes=1))
    await _sale_beat(
        db,
        NOW - timedelta(hours=5),
        {arrow: {"kept": 1, "found": 1, "read": True, "nightsWithout": 0}},
    )

    assert await health_checks.check_deal_freshness(db, NOW) == [("deals:freshness", None)]


async def test_with_no_sale_run_yet_the_shop_half_says_nothing(db: AsyncSession) -> None:
    arrow = await _sale_shop(db, "Arrow")
    await _deal(db, arrow, NOW - timedelta(days=1))

    assert await health_checks.check_deal_freshness(db, NOW) == [("deals:freshness", None)]
