"""AS3 against Postgres: namesakes stay unmatched, a deal's link follows tonight's match, and
an empty Wanted is said on Deals and in the sale-season push. These run in CI.

Wave 3 (`docs/reviews/BATCH_61_PRICES_VALUE_DEALS_REVIEW.md`): Arrow's yearless "Candyman
Blu-ray" was filed under the 2021 film, the first the database returned, while Arrow's disc is
the 1992 one (MK61-05); and with Wanted empty since 24 Nov, the 12 Dec sale push sent two people
to an empty list, while Deals showed only eBay upgrades without saying why (MK61-06, UX62-03).
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.auth import get_current_user
from src.database import get_db
from src.main import app
from src.models.deal import Deal
from src.models.movie import Movie
from src.models.notification import Notification
from src.models.profile import Profile, UserRole
from src.models.release_calendar import ReleaseCalendarEntry
from src.models.wanted import Retailer, WantedItem
from src.services.ebay_watch.catalogue import NOTHING_WANTED, nothing_wanted
from src.services.reminders import ReminderSummary, notify_upcoming_sales
from src.services.sale_seasons import SALE_EVENT_TYPE
from src.services.scraping import deals_runner
from src.services.scraping.deals import DealCandidate
from src.services.scraping.deals_runner import match_to_film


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


async def _film(db: AsyncSession, title: str, year: int | None = None) -> Movie:
    film = Movie(id=uuid.uuid4(), tmdb_id=None, title=title, original_title=title, year=year)
    db.add(film)
    await db.flush()
    return film


async def _admin(db: AsyncSession) -> Profile:
    person = Profile(
        id=uuid.uuid4(),
        display_name=f"AS3 admin {uuid.uuid4().hex[:6]}",
        role=UserRole.admin,
        pin_hash="test-pin-hash",
    )
    db.add(person)
    await db.flush()
    return person


async def _empty_wanted(db: AsyncSession) -> None:
    """Wanted as production has held it since 24 Nov: every want removed (rolled back)."""
    await db.execute(
        update(WantedItem)
        .where(WantedItem.deleted_at.is_(None))
        .values(deleted_at=datetime(2026, 11, 24, 18, 47))
    )
    await db.flush()


async def _want(db: AsyncSession) -> None:
    film = await _film(db, f"AS3 wanted film {uuid.uuid4().hex[:6]}", 1999)
    db.add(WantedItem(id=uuid.uuid4(), movie_id=film.id, currency="GBP", is_active=True))
    await db.flush()


# ---------------------------------------------------------------------------
# MK61-05: equal yearless namesakes stay unmatched (#151)
# ---------------------------------------------------------------------------


async def test_a_yearless_title_naming_two_namesakes_matches_neither(db: AsyncSession) -> None:
    """24 Dec: Arrow's "Candyman Blu-ray" was filed under the 2021 film."""
    await _film(db, "Candyman", 1992)
    await _film(db, "Candyman", 2021)

    assert await match_to_film(db, "Candyman Blu-ray") is None


async def test_a_year_in_the_title_still_chooses_between_namesakes(db: AsyncSession) -> None:
    original = await _film(db, "Candyman", 1992)
    await _film(db, "Candyman", 2021)

    assert await match_to_film(db, "Candyman (1992) Blu-ray") is original


async def test_a_film_with_more_words_is_not_a_namesake(db: AsyncSession) -> None:
    """ "Underworld U.S.A." loses its initials to the word rule, so it matches "Underworld
    Limited Edition 4K UHD" as fully as "Underworld" does; it is not the same title, so the
    listing is not left unmatched for it."""
    underworld = await _film(db, "Underworld", 2003)
    await _film(db, "Underworld U.S.A.", 1961)

    assert await match_to_film(db, "Underworld Limited Edition 4K UHD") is underworld


async def test_a_deals_link_is_tonights_match_and_is_cleared_when_there_is_none(
    db: AsyncSession,
) -> None:
    """A deal filed under the wrong film by an earlier rule is unfiled the next night it is
    seen; before AS3 a match was only ever added, so the 2021 film kept Arrow's Candyman."""
    remake = await _film(db, "Candyman", 2021)
    shop = Retailer(
        id=uuid.uuid4(),
        name=f"AS3 shop {uuid.uuid4().hex[:6]}",
        base_url="https://www.arrowfilms.com",
        scraper_type="built_in",
        scraper_config={},
        enabled=True,
        currency="GBP",
    )
    db.add(shop)
    await db.flush()
    url = "https://www.arrowfilms.com/p/candyman-blu-ray/1/"
    deal = Deal(
        id=uuid.uuid4(),
        retailer_id=shop.id,
        retailer_name_snapshot=shop.name,
        movie_id=remake.id,
        tmdb_id=remake.tmdb_id,
        title_snapshot="Candyman Blu-ray",
        url=url,
        image_url="https://www.arrowfilms.com/images/candyman.jpg",
        format_code="blu_ray",
        price=Decimal("18.00"),
        was_price=Decimal("24.99"),
        currency="GBP",
        discount_percent=28,
        first_seen_at_utc=datetime(2026, 12, 24, 3, 2),
        last_seen_at_utc=datetime(2026, 12, 24, 3, 2),
    )
    db.add(deal)
    await db.flush()
    candidate = DealCandidate(
        title="Candyman Blu-ray",
        price=Decimal("18.00"),
        was_price=Decimal("24.99"),
        currency="GBP",
        url=url,
        image_url="https://www.arrowfilms.com/images/candyman.jpg",
    )

    await deals_runner._upsert(db, shop, candidate, None, "blu_ray", datetime(2026, 12, 26, 3, 2))
    await db.flush()
    await db.refresh(deal)

    assert deal.movie_id is None
    assert deal.tmdb_id is None
    assert deal.last_seen_at_utc == datetime(2026, 12, 26, 3, 2)


# ---------------------------------------------------------------------------
# MK61-06, UX62-03: while Wanted is empty, Deals and the sale push say so
# ---------------------------------------------------------------------------


async def test_deals_says_when_nothing_is_on_wanted(db: AsyncSession) -> None:
    admin = await _admin(db)

    async def override_db() -> AsyncIterator[AsyncSession]:
        yield db

    async def override_user() -> Profile:
        return admin

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = override_user
    await _empty_wanted(db)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        empty = await client.get("/api/v1/deals")
        await _want(db)
        wanted = await client.get("/api/v1/deals")

    assert empty.status_code == 200
    assert empty.json()["wantedEmpty"] is True
    assert wanted.json()["wantedEmpty"] is False


async def test_a_paused_want_is_not_on_wanted_for_the_scan(db: AsyncSession) -> None:
    await _empty_wanted(db)
    film = await _film(db, f"AS3 paused film {uuid.uuid4().hex[:6]}", 1999)
    db.add(WantedItem(id=uuid.uuid4(), movie_id=film.id, currency="GBP", is_active=False))
    await db.flush()

    assert await nothing_wanted(db) is True


async def _sale_push(db: AsyncSession) -> Notification:
    """The sale-season push one admin is written for a sale 14 days away."""
    admin = await _admin(db)
    as_of = date(2027, 12, 12)
    entry = ReleaseCalendarEntry(
        id=uuid.uuid4(),
        title="AS3 Boxing Day Sales",
        release_type=SALE_EVENT_TYPE,
        release_date=as_of + timedelta(days=14),
        notified=False,
    )
    db.add(entry)
    await db.flush()
    await notify_upcoming_sales(
        db, as_of=as_of, now=datetime(2027, 12, 12, 8, 0), summary=ReminderSummary(as_of=as_of)
    )
    await db.flush()
    push = await db.scalar(
        select(Notification).where(
            Notification.user_id == admin.id,
            Notification.dedupe_key == f"sale-event:{entry.id}:{admin.id}",
        )
    )
    assert push is not None
    return push


async def test_the_sale_push_says_wanted_is_empty_and_opens_deals(db: AsyncSession) -> None:
    """12 Dec: "Now is a good time to check your wanted list", opening an empty Wanted."""
    await _empty_wanted(db)

    push = await _sale_push(db)

    assert push.url == "/deals"
    assert NOTHING_WANTED in push.body
    assert "wanted list" not in push.body


async def test_the_sale_push_opens_wanted_while_something_is_on_it(db: AsyncSession) -> None:
    await _want(db)

    push = await _sale_push(db)

    assert push.url == "/wanted"
    assert push.body.endswith("Now is a good time to check your wanted list.")
