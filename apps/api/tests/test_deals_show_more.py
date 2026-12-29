"""Deals reaches every deal (#469): a longer list on asking, never a deal twice and none skipped.

Until now the feed sent its first 60 with a total, and 200 at the very most: 60 of 287 on 27 Dec.
"Show more" asks for a list 60 longer each time.
"""

from __future__ import annotations

import random
import uuid
from collections.abc import AsyncIterator
from datetime import timedelta
from decimal import Decimal
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.auth import get_current_user
from src.clock import utcnow
from src.database import get_db
from src.main import app
from src.models.deal import Deal
from src.models.profile import Profile, UserRole
from src.models.wanted import Retailer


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


@pytest_asyncio.fixture
async def client(db: AsyncSession) -> AsyncIterator[AsyncClient]:
    admin = Profile(
        id=uuid.uuid4(),
        display_name=f"Show more admin {uuid.uuid4().hex[:6]}",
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
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as made:
        yield made


async def _sale(db: AsyncSession, count: int, **columns: Any) -> tuple[Retailer, list[Deal]]:
    """A shop with this many live deals. Prices rise with the number, so number 0 leads the feed."""
    shop = Retailer(
        id=uuid.uuid4(),
        name=f"Shop {uuid.uuid4().hex[:8]}",
        base_url="https://shop.test",
        scraper_type="built_in",
        scraper_config={},
        enabled=True,
        currency="GBP",
    )
    db.add(shop)
    await db.flush()
    now = utcnow() - timedelta(hours=1)
    deals = [
        Deal(
            id=uuid.uuid4(),
            retailer_id=shop.id,
            retailer_name_snapshot=shop.name,
            title_snapshot=f"Film {number:03} Blu-ray",
            url=f"https://shop.test/products/{number}",
            format_code="blu_ray",
            price=Decimal("5.00") + Decimal(number) / 100,
            currency="GBP",
            first_seen_at_utc=now,
            last_seen_at_utc=now,
        )
        for number in range(count)
    ]
    for deal in deals:
        for name, value in columns.items():
            setattr(deal, name, value)
    # Written in no order, so nothing here leans on the order the rows went in.
    db.add_all(random.Random(29).sample(deals, len(deals)))
    await db.flush()
    return shop, deals


async def _ask(client: AsyncClient, shop: Retailer, **query: Any) -> dict[str, Any]:
    answer = await client.get("/api/v1/deals", params={"retailer": shop.name, **query})
    assert answer.status_code == 200
    body: dict[str, Any] = answer.json()
    return body


def _ids(body: dict[str, Any]) -> list[str]:
    return [item["id"] for item in body["items"]]


async def test_a_web_build_that_sends_no_number_still_gets_the_first_sixty(
    db: AsyncSession, client: AsyncClient
) -> None:
    shop, deals = await _sale(db, 130)

    body = await _ask(client, shop)

    assert _ids(body) == [str(deal.id) for deal in deals[:60]]
    assert body["total"] == 130
    # The answer's shape is what it was, so the shared schema reads it unchanged.
    assert set(body) == {"items", "total", "retailers", "genres", "sources", "wantedEmpty"}


async def test_each_longer_list_begins_with_the_shorter_one_until_none_are_left(
    db: AsyncSession, client: AsyncClient
) -> None:
    shop, deals = await _sale(db, 230)
    whole = [str(deal.id) for deal in deals]

    for shown in (60, 120, 180, 240):  # 200 was the most that could be asked for
        body = await _ask(client, shop, limit=shown)
        assert _ids(body) == whole[:shown]
        assert body["total"] == 230


async def test_deals_alike_in_everything_keep_one_order(
    db: AsyncSession, client: AsyncClient
) -> None:
    """Nothing but the id tells them apart. Without it their order was whatever the database
    gave that time, and a deal at the edge of one list could miss the next."""
    shop, deals = await _sale(db, 70, title_snapshot="The same disc", price=Decimal("7.99"))

    body = await _ask(client, shop, limit=120)

    assert _ids(body) == sorted(str(deal.id) for deal in deals)


async def test_a_deal_dismissed_between_two_lists_skips_and_repeats_nothing(
    db: AsyncSession, client: AsyncClient
) -> None:
    shop, deals = await _sale(db, 130)
    first = _ids(await _ask(client, shop))

    gone = await client.post(f"/api/v1/deals/{first[9]}/dismiss", json={"dismissed": True})
    assert gone.status_code == 200
    body = await _ask(client, shop, limit=120)

    left = [str(deal.id) for deal in deals if str(deal.id) != first[9]]
    assert _ids(body) == left[:120]
    assert body["total"] == 129


async def test_a_filter_counts_and_reaches_only_its_own_deals(
    db: AsyncSession, client: AsyncClient
) -> None:
    shop, deals = await _sale(db, 150)
    for deal in deals[::2]:
        deal.format_code = "dvd"
    await db.flush()
    dvds = [str(deal.id) for deal in deals[::2]]

    assert _ids(await _ask(client, shop, formatCode="dvd")) == dvds[:60]
    body = await _ask(client, shop, formatCode="dvd", limit=120)
    assert _ids(body) == dvds
    assert body["total"] == 75


@pytest.mark.parametrize("limit", ["0", "-60", "all"])
async def test_a_number_that_is_not_one_is_refused(client: AsyncClient, limit: str) -> None:
    answer = await client.get("/api/v1/deals", params={"limit": limit})
    assert answer.status_code == 422
