"""AJ2 (#411): each push goes to the people it concerns, and nobody else.

Every rule is tried with the house as it will be: Craig (admin), Mark (full access, keeps the
shelves), Pat (full access, keeps no shelves), and two members, Sam and Jo. The test database has
seeded people of its own, so each assertion is about these five only.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import date, datetime, timedelta

import pytest
import pytest_asyncio
from fastapi import Request
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import get_current_user
from src.clock import utc_today
from src.database import get_db
from src.main import app
from src.models.collection_item import CollectionItem
from src.models.loan import Loan
from src.models.movie import Movie
from src.models.notification import Notification, NotificationCategory
from src.models.profile import Profile, UserRole
from src.models.release_calendar import ReleaseCalendarEntry
from src.routers import trash
from src.services.audiences import categories_for
from src.services.collection_additions import queue_addition
from src.services.ebay_watch import runs as ebay_runs
from src.services.reminders import SALE_LEAD_DAYS, run_reminders
from src.services.sale_seasons import black_friday, seed_year
from src.services.scraping.alerts import AlertCandidate, queue_price_drop_alerts
from tests.test_needs_you_api import api_session as api_session
from tests.test_price_alerts_and_history import _check, _retailer, _want

ACTOR = "x-test-actor"


@dataclass
class House:
    craig: Profile
    mark: Profile
    pat: Profile
    sam: Profile
    jo: Profile

    def everyone(self) -> list[Profile]:
        return [self.craig, self.mark, self.pat, self.sam, self.jo]

    def names(self, ids: set[uuid.UUID]) -> set[str]:
        return {
            name
            for name, person in vars(self).items()
            if isinstance(person, Profile) and person.id in ids
        }


async def _person(db: AsyncSession, role: UserRole, name: str, *, keeps: bool = False) -> Profile:
    person = Profile(
        id=uuid.uuid4(),
        display_name=f"AJ2 {name} {uuid.uuid4().hex[:8]}",
        pin_hash=None,
        role=role,
        keeps_shelves=keeps,
    )
    db.add(person)
    await db.flush()
    return person


@pytest_asyncio.fixture
async def house(api_session: AsyncSession) -> House:
    return House(
        craig=await _person(api_session, UserRole.admin, "Craig"),
        mark=await _person(api_session, UserRole.viewer, "Mark", keeps=True),
        pat=await _person(api_session, UserRole.viewer, "Pat"),
        sam=await _person(api_session, UserRole.member, "Sam"),
        jo=await _person(api_session, UserRole.member, "Jo"),
    )


async def _told(db: AsyncSession, house: House, category: str) -> set[str]:
    """Which of the five were written a notification in ``category``."""
    rows = await db.scalars(
        select(Notification.user_id).where(
            Notification.category == category,
            Notification.user_id.in_([person.id for person in house.everyone()]),
        )
    )
    return house.names(set(rows.all()))


async def _disc(db: AsyncSession, title: str = "Heat") -> CollectionItem:
    movie = Movie(id=uuid.uuid4(), title=title, original_title=title, media_type="film", year=1995)
    db.add(movie)
    await db.flush()
    item = CollectionItem(id=uuid.uuid4(), movie_id=movie.id, formats=["blu_ray"])
    db.add(item)
    await db.flush()
    return item


@pytest_asyncio.fixture
async def client_as(
    api_session: AsyncSession, house: House, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[AsyncClient]:
    delivered: list[uuid.UUID] = []

    async def fake_deliver(_db: AsyncSession, people: list[uuid.UUID]) -> None:
        delivered.extend(people)

    monkeypatch.setattr(trash, "deliver_now", fake_deliver)

    async def override_db() -> AsyncIterator[AsyncSession]:
        yield api_session

    async def override_user(request: Request) -> Profile:
        person: Profile = getattr(house, request.headers[ACTOR])
        return person

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = override_user
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            client.delivered = delivered  # type: ignore[attr-defined]
            yield client
    finally:
        app.dependency_overrides.clear()


async def _ask(client: AsyncClient, who: str, asker: Profile, item: CollectionItem) -> None:
    answer = await client.post(
        "/api/v1/loans",
        headers={ACTOR: who},
        json={
            "collectionItemId": str(item.id),
            "borrowerProfileId": str(asker.id),
            "state": "asked_for",
            "neededBy": (utc_today() + timedelta(days=3)).isoformat(),
        },
    )
    assert answer.status_code == 201, answer.text


# ---------------------------------------------------------------------------
# A request to borrow → the people who keep the shelves, never the asker
# ---------------------------------------------------------------------------


async def test_a_members_request_to_borrow_tells_the_keepers_and_nobody_else(
    api_session: AsyncSession, house: House, client_as: AsyncClient
) -> None:
    await _ask(client_as, "sam", house.sam, await _disc(api_session))

    assert await _told(api_session, house, "loans") == {"craig", "mark"}
    assert house.names(set(client_as.delivered)) == {"craig", "mark"}  # type: ignore[attr-defined]


async def test_a_member_hears_nothing_of_anothers_request(
    api_session: AsyncSession, house: House, client_as: AsyncClient
) -> None:
    await _ask(client_as, "jo", house.jo, await _disc(api_session))

    told = await _told(api_session, house, "loans")
    assert "sam" not in told and "jo" not in told
    assert told == {"craig", "mark"}


async def test_a_keeper_asking_is_not_told_of_their_own_request(
    api_session: AsyncSession, house: House, client_as: AsyncClient
) -> None:
    await _ask(client_as, "mark", house.mark, await _disc(api_session))

    assert await _told(api_session, house, "loans") == {"craig"}


# ---------------------------------------------------------------------------
# An overdue loan → the people who keep the shelves and the borrower
# ---------------------------------------------------------------------------


async def _overdue(db: AsyncSession, borrower: Profile | None, *, as_of: date) -> Loan:
    item = await _disc(db)
    loan = Loan(
        id=uuid.uuid4(),
        collection_item_id=item.id,
        borrower_name=borrower.display_name if borrower else "Dave",
        borrower_profile_id=borrower.id if borrower else None,
        lent_date=as_of - timedelta(days=17),
        due_date=as_of - timedelta(days=3),
    )
    db.add(loan)
    await db.flush()
    return loan


async def test_an_overdue_loan_tells_the_keepers_and_the_borrower(
    api_session: AsyncSession, house: House
) -> None:
    as_of = date(2026, 3, 1)
    await _overdue(api_session, house.sam, as_of=as_of)

    await run_reminders(api_session, as_of=as_of, seed_seasons=False)

    assert await _told(api_session, house, "loans") == {"craig", "mark", "sam"}
    # Since AQ1 (#444) the same run also sends Sam the morning "Needs you" push, so read the loan's.
    sams = await api_session.scalar(
        select(Notification.body).where(
            Notification.user_id == house.sam.id,
            Notification.category == NotificationCategory.loans,
        )
    )
    assert sams is not None and sams.startswith("You've had it since")


async def test_an_overdue_loan_to_someone_outside_the_app_tells_the_keepers(
    api_session: AsyncSession, house: House
) -> None:
    as_of = date(2026, 3, 1)
    await _overdue(api_session, None, as_of=as_of)

    await run_reminders(api_session, as_of=as_of, seed_seasons=False)

    assert await _told(api_session, house, "loans") == {"craig", "mark"}


# ---------------------------------------------------------------------------
# Money → full access only
# ---------------------------------------------------------------------------


async def test_a_price_drop_tells_full_access_only(api_session: AsyncSession, house: House) -> None:
    movie = Movie(id=uuid.uuid4(), title="Heat", original_title="Heat", media_type="film")
    api_session.add(movie)
    await api_session.flush()
    want = await _want(api_session, movie, max_price="25.00")
    check = await _check(
        api_session, want, await _retailer(api_session), price="19.99", when=datetime(2026, 4, 1)
    )

    await queue_price_drop_alerts(
        api_session, [AlertCandidate(check=check, wanted=want)], now=datetime(2026, 4, 1, 3, 0)
    )

    assert await _told(api_session, house, "deals") == {"craig", "mark", "pat"}


async def test_a_sale_season_tells_full_access_only(
    api_session: AsyncSession, house: House
) -> None:
    await seed_year(api_session, 2026)
    two_weeks_before = black_friday(2026) - timedelta(days=SALE_LEAD_DAYS)

    await run_reminders(api_session, as_of=two_weeks_before, now=datetime(2026, 11, 13, 10, 0))

    assert await _told(api_session, house, "sale_events") == {"craig", "mark", "pat"}


async def test_a_disc_about_to_go_on_sale_tells_full_access_only(
    api_session: AsyncSession, house: House
) -> None:
    as_of = date(2026, 4, 1)
    api_session.add(
        ReleaseCalendarEntry(
            id=uuid.uuid4(),
            title="Nosferatu",
            release_type="4k_uhd_release",
            release_date=as_of + timedelta(days=3),
            region="GB",
        )
    )
    await api_session.flush()

    await run_reminders(api_session, as_of=as_of, seed_seasons=False)

    assert await _told(api_session, house, "releases") == {"craig", "mark", "pat"}


async def test_an_ebay_find_is_for_full_access_only(
    api_session: AsyncSession, house: House
) -> None:
    people = set(await ebay_runs._people(api_session))
    assert house.names(people) == {"craig", "mark", "pat"}


# ---------------------------------------------------------------------------
# A disc added → the admins (AJ1)
# ---------------------------------------------------------------------------


async def test_a_disc_added_tells_the_admins_only(api_session: AsyncSession, house: House) -> None:
    item = await _disc(api_session, "Thief")
    movie = await api_session.get(Movie, item.movie_id)
    assert movie is not None

    told = await queue_addition(api_session, actor=house.mark, movie=movie, item_id=item.id)

    assert house.names(set(told)) == {"craig"}


# ---------------------------------------------------------------------------
# Settings show only what a person can be sent
# ---------------------------------------------------------------------------


async def test_each_persons_settings_offer_only_what_they_can_be_sent(house: House) -> None:
    assert categories_for(house.craig) == [
        "deals",
        "sale_events",
        "releases",
        "loans",
        "movie_night",
        "collection_additions",
        "cinemas",
        # AQ1 (#444): everyone has the morning Needs you switch.
        "daily_reminder",
    ]
    assert categories_for(house.mark) == [
        "deals",
        "sale_events",
        "releases",
        "loans",
        "movie_night",
        "cinemas",
        "daily_reminder",
    ]
    assert categories_for(house.sam) == ["loans", "movie_night", "cinemas", "daily_reminder"]


async def test_a_members_settings_answer_names_no_money_switch(
    api_session: AsyncSession, house: House, client_as: AsyncClient
) -> None:
    mine = (await client_as.get("/api/v1/notifications/preferences", headers={ACTOR: "sam"})).json()
    marks = (
        await client_as.get("/api/v1/notifications/preferences", headers={ACTOR: "mark"})
    ).json()

    assert mine["receives"] == ["loans", "movie_night", "cinemas", "daily_reminder"]
    assert "deals" in marks["receives"]
