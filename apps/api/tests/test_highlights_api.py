"""Home's Highlights — Batch V5, `DECISIONS.md` #228 ("a mix of all").

Three rows in one request: films on the shelf rated 4½ or 5 and whose ratings those are,
the most rewatched films across both diaries, and the most valuable discs at their stored
value. Every test runs inside a rolled-back transaction, beside the two people the
migrations create, so lists of people are checked by membership rather than equality.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from datetime import date, datetime
from decimal import Decimal

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.auth import get_current_user
from src.database import get_db
from src.main import app
from src.models.collection_item import CollectionItem
from src.models.movie import Movie
from src.models.profile import Profile, UserRole
from src.models.valuation import DiscValuation
from src.models.watch_log import WatchLog
from src.services.found_for import stamp


@pytest_asyncio.fixture
async def api_session(db_conn: AsyncConnection) -> AsyncIterator[AsyncSession]:
    session = AsyncSession(
        bind=db_conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )
    try:
        yield session
    finally:
        await session.close()


async def _person(session: AsyncSession, name: str, role: UserRole) -> Profile:
    profile = Profile(id=uuid.uuid4(), display_name=f"{name} {uuid.uuid4().hex[:6]}", role=role)
    session.add(profile)
    await session.flush()
    return profile


@pytest_asyncio.fixture
async def rater(api_session: AsyncSession) -> Profile:
    return await _person(api_session, "Rater", UserRole.admin)


@pytest_asyncio.fixture
async def other(api_session: AsyncSession) -> Profile:
    return await _person(api_session, "Other", UserRole.viewer)


@pytest_asyncio.fixture
async def client(api_session: AsyncSession, other: Profile) -> AsyncIterator[AsyncClient]:
    """Signed in as the viewer: the panel is for both people."""

    async def override_db() -> AsyncIterator[AsyncSession]:
        yield api_session

    async def override_user() -> Profile:
        return other

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = override_user
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as http_client:
            yield http_client
    finally:
        app.dependency_overrides.clear()


async def _film(
    session: AsyncSession,
    title: str,
    *,
    formats: list[str] | None = None,
    listing_status: str = "in_collection",
    copies: int = 1,
) -> Movie:
    """A film, with ``copies`` discs of it on the shelf unless ``formats`` is empty."""
    movie = Movie(id=uuid.uuid4(), title=title, original_title=title, year=1990)
    session.add(movie)
    await session.flush()
    if formats != []:
        for _ in range(copies):
            session.add(
                CollectionItem(
                    id=uuid.uuid4(),
                    movie_id=movie.id,
                    formats=formats or ["blu_ray"],
                    listing_status=listing_status,
                )
            )
        await session.flush()
    return movie


async def _watch(
    session: AsyncSession,
    movie: Movie,
    person: Profile,
    on: date,
    rating: str | None = None,
    *,
    deleted: bool = False,
) -> None:
    session.add(
        WatchLog(
            id=uuid.uuid4(),
            movie_id=movie.id,
            user_id=person.id,
            watched_at=on,
            personal_rating=Decimal(rating) if rating is not None else None,
            deleted_at=datetime(2026, 9, 9) if deleted else None,
        )
    )
    await session.flush()


async def _value(
    session: AsyncSession,
    movie: Movie,
    fmt: str,
    price: str | None,
    *,
    sample: int = 7,
    before_x6: bool = False,
) -> None:
    """A stored value as runs write one since Batch X6: the median of ``sample`` used listings,
    £1 either side of it. ``before_x6`` writes one without the groups, which no list shows."""
    amount = Decimal(price) if price is not None else None
    groups: dict[str, object] = {}
    if not before_x6:
        groups = {
            "value_basis": "used" if amount is not None else None,
            "low": amount - 1 if amount is not None else None,
            "high": amount + 1 if amount is not None else None,
            "used_median": amount,
            "used_count": sample,
            "new_count": 0,
        }
    session.add(
        DiscValuation(
            id=uuid.uuid4(),
            movie_id=movie.id,
            found_for=stamp(movie),
            format_code=fmt,
            status="priced" if price is not None else "not_priced",
            price=amount,
            sample_size=sample,
            basis="current asking prices",
            search_query=movie.title,
            checked_utc=datetime(2026, 9, 26, 3, 0),
            **groups,
        )
    )
    await session.flush()


async def _highlights(client: AsyncClient) -> dict[str, object]:
    response = await client.get("/api/v1/highlights")
    assert response.status_code == 200, response.text
    body: dict[str, object] = response.json()
    return body


async def test_every_row_is_empty_when_there_is_nothing_to_show(client: AsyncClient) -> None:
    body = await _highlights(client)
    top = body["topRated"]
    assert isinstance(top, dict)
    assert top["items"] == []
    assert body["mostRewatched"] == []
    assert body["mostValuable"] == []
    assert body["recentlyAdded"] == []


async def test_the_read_carries_no_ones_ratings_and_no_unrated_names(
    client: AsyncClient, api_session: AsyncSession, rater: Profile, other: Profile
) -> None:
    """AS5 (PV59-01, decision 1 of #452): no screen shows the top-rated row (AA1), so the read
    no longer sends each person's top ratings, nor the names of those who rated nothing. The
    row keeps its shape, empty, for apps already installed."""
    # Each film watched once, so Most rewatched (which names whose viewings) stays empty.
    await _watch(
        api_session, await _film(api_session, "Five Stars"), rater, date(2026, 5, 1), "5.0"
    )
    await _watch(api_session, await _film(api_session, "Half"), rater, date(2026, 5, 2), "4.5")

    response = await client.get("/api/v1/highlights")

    assert response.json()["topRated"] == {"items": [], "ratedBy": [], "notRatedBy": []}
    assert '"rating"' not in response.text
    # Before AS5 the rater was "rated by" and the other "not rated by", by name.
    assert rater.display_name not in response.text
    assert other.display_name not in response.text


async def test_most_rewatched_counts_both_diaries_and_says_whose(
    client: AsyncClient, api_session: AsyncSession, rater: Profile, other: Profile
) -> None:
    thrice = await _film(api_session, "Watched Three Times")
    twice = await _film(api_session, "Watched Twice")
    once = await _film(api_session, "Watched Once")
    not_owned = await _film(api_session, "Seen Twice Elsewhere", formats=[])

    await _watch(api_session, thrice, rater, date(2025, 1, 1))
    await _watch(api_session, thrice, rater, date(2026, 1, 1))
    await _watch(api_session, thrice, other, date(2026, 2, 1))
    await _watch(api_session, twice, other, date(2026, 3, 1))
    await _watch(api_session, twice, other, date(2026, 4, 1))
    await _watch(api_session, twice, other, date(2026, 4, 2), deleted=True)
    await _watch(api_session, once, rater, date(2026, 4, 1))
    await _watch(api_session, not_owned, rater, date(2026, 5, 1))
    await _watch(api_session, not_owned, rater, date(2026, 5, 2))

    rows = (await _highlights(client))["mostRewatched"]
    assert isinstance(rows, list)
    # Across both diaries, not only what is on the shelf; a deleted viewing does not count.
    assert [(row["title"], row["viewings"]) for row in rows] == [
        ("Watched Three Times", 3),
        ("Seen Twice Elsewhere", 2),
        ("Watched Twice", 2),
    ]
    assert sorted((p["personName"], p["viewings"]) for p in rows[0]["byPerson"]) == sorted(
        [(rater.display_name, 2), (other.display_name, 1)]
    )


async def test_most_valuable_is_owned_discs_at_their_stored_value_with_its_basis(
    client: AsyncClient, api_session: AsyncSession
) -> None:
    uhd = await _film(api_session, "Dear 4K", formats=["4k_uhd"], copies=2)
    bluray = await _film(api_session, "Middling Blu-ray", formats=["blu_ray"])
    combo = await _film(api_session, "Combo Pack", formats=["4k_uhd", "blu_ray"])
    unowned = await _film(api_session, "Priced Not Owned", formats=[])
    unpriced = await _film(api_session, "Too Few Listings", formats=["dvd"])
    new_copy = await _film(api_session, "Priced Before X6", formats=["4k_uhd"])

    await _value(api_session, uhd, "4k_uhd", "40.00")
    await _value(api_session, bluray, "blu_ray", "25.50")
    # A combo disc is valued as its best format, so its Blu-ray price is not its value.
    await _value(api_session, combo, "blu_ray", "60.00")
    await _value(api_session, unowned, "4k_uhd", "99.00")
    await _value(api_session, unpriced, "dvd", None)
    # A new copy's price from before Batch X6 waits for its run, and no list shows it.
    await _value(api_session, new_copy, "4k_uhd", "80.00", before_x6=True)

    rows = (await _highlights(client))["mostValuable"]
    assert isinstance(rows, list)
    assert [(row["title"], row["price"], row["formatCode"]) for row in rows] == [
        ("Dear 4K", "40.00", "4k_uhd"),
        ("Middling Blu-ray", "25.50", "blu_ray"),
    ]
    first = rows[0]
    assert first["basis"] == "current asking prices"
    assert first["sampleSize"] == 7
    # Batch X6: what stands behind it, for "7 used listings, £39–£41".
    assert (first["valueBasis"], first["factor"], first["low"], first["high"]) == (
        "used",
        None,
        "39.00",
        "41.00",
    )
    assert first["valuedAs"] == "as used copies"
    assert first["currency"] == "GBP"
    assert first["copies"] == 2
    assert first["checkedAt"].startswith("2026-09-26T03:00:00")


async def test_each_row_is_short(
    client: AsyncClient, api_session: AsyncSession, rater: Profile
) -> None:
    for number in range(15):
        film = await _film(api_session, f"Film {number:02d}")
        await _watch(api_session, film, rater, date(2026, 1, 1 + number), "5.0")
        await _watch(api_session, film, rater, date(2026, 2, 1 + number))
        await _value(api_session, film, "blu_ray", f"{10 + number}.00")

    body = await _highlights(client)
    assert isinstance(body["mostRewatched"], list) and len(body["mostRewatched"]) == 12
    assert isinstance(body["mostValuable"], list) and len(body["mostValuable"]) == 12


async def test_it_needs_a_signed_in_person(api_session: AsyncSession) -> None:
    async def override_db() -> AsyncIterator[AsyncSession]:
        yield api_session

    app.dependency_overrides[get_db] = override_db
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as anon:
            response = await anon.get("/api/v1/highlights")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 401


# --- AE2 (#355, points 2 and 15): Recently added ---------------------------------------


async def _added(
    session: AsyncSession,
    movie: Movie,
    by: Profile | None,
    at: datetime,
    *,
    formats: list[str] | None = None,
    listing_status: str = "in_collection",
    trashed: bool = False,
) -> CollectionItem:
    """A copy added in the app: it carries who added it and when, as a spreadsheet row does not."""
    copy = CollectionItem(
        id=uuid.uuid4(),
        movie_id=movie.id,
        formats=formats or ["blu_ray"],
        listing_status=listing_status,
        added_by=by.id if by is not None else None,
        added_at_utc=at,
        deleted_at=datetime(2026, 11, 6) if trashed else None,
    )
    session.add(copy)
    await session.flush()
    return copy


def _recent(body: dict[str, object]) -> list[dict[str, object]]:
    rows = body["recentlyAdded"]
    assert isinstance(rows, list)
    return rows


async def test_recently_added_is_newest_first_naming_who_when_and_the_copy_formats(
    client: AsyncClient, api_session: AsyncSession, rater: Profile, other: Profile
) -> None:
    older = await _film(api_session, "Older Addition", formats=[])
    newer = await _film(api_session, "Newer Addition", formats=[])
    await _added(api_session, older, rater, datetime(2026, 10, 10, 19, 0))
    await _added(
        api_session, newer, other, datetime(2026, 11, 5, 20, 26), formats=["4k_uhd", "blu_ray"]
    )

    rows = _recent(await _highlights(client))
    assert [row["title"] for row in rows] == ["Newer Addition", "Older Addition"]
    assert rows[0]["addedBy"] == other.display_name
    assert rows[0]["formats"] == ["4k_uhd", "blu_ray"]
    assert isinstance(rows[0]["addedAt"], str) and rows[0]["addedAt"].startswith(
        "2026-11-05T20:26:00"
    )
    assert rows[1]["addedBy"] == rater.display_name


async def test_recently_added_shows_a_film_once_at_its_newest_owned_copy(
    client: AsyncClient, api_session: AsyncSession, rater: Profile, other: Profile
) -> None:
    """Contagion on 5 Nov: a 4K added, then the old Blu-ray copy moved to the Trash."""
    film = await _film(api_session, "Contagion Twice", formats=[])
    await _added(api_session, film, other, datetime(2026, 11, 4, 21, 31), formats=["4k_uhd"])
    await _added(api_session, film, rater, datetime(2026, 11, 5, 20, 26), trashed=True)
    await _added(api_session, film, rater, datetime(2026, 11, 6, 9, 0), listing_status="sold")

    rows = [row for row in _recent(await _highlights(client)) if row["title"] == "Contagion Twice"]
    assert len(rows) == 1
    assert rows[0]["formats"] == ["4k_uhd"]
    assert rows[0]["addedBy"] == other.display_name


async def test_recently_added_leaves_out_spreadsheet_rows_and_films_no_longer_owned(
    client: AsyncClient, api_session: AsyncSession, rater: Profile
) -> None:
    await _film(api_session, "From The Spreadsheet")
    gone = await _film(api_session, "Sold On", formats=[])
    await _added(api_session, gone, rater, datetime(2026, 11, 1), listing_status="sold")
    binned = await _film(api_session, "In The Trash", formats=[])
    await _added(api_session, binned, rater, datetime(2026, 11, 2), trashed=True)
    listed = await _film(api_session, "Listed For Sale", formats=[])
    await _added(api_session, listed, None, datetime(2026, 11, 3), listing_status="listed_for_sale")

    rows = _recent(await _highlights(client))
    titles = [row["title"] for row in rows]
    assert "From The Spreadsheet" not in titles
    assert "Sold On" not in titles
    assert "In The Trash" not in titles
    # Still owned while it is listed; whoever added it has gone, so it names nobody.
    assert [row["addedBy"] for row in rows if row["title"] == "Listed For Sale"] == [None]


async def test_recently_added_is_a_short_row(
    client: AsyncClient, api_session: AsyncSession, rater: Profile
) -> None:
    for number in range(15):
        film = await _film(api_session, f"Added {number:02d}", formats=[])
        await _added(api_session, film, rater, datetime(2026, 10, 10 + number))

    rows = _recent(await _highlights(client))
    assert len(rows) == 12
    assert rows[0]["title"] == "Added 14"


async def test_a_paused_person_leaves_most_rewatched_and_recently_added(
    client: AsyncClient, api_session: AsyncSession, rater: Profile
) -> None:
    """AS6 (PV59-03): a paused person's name and viewings stayed on Home. Paused, their viewings
    leave Most rewatched (the film's count with them) and their name leaves Recently added;
    the copy stays, as it is the collection's."""
    film = await _film(api_session, "Twice Each", formats=[])
    leaver = await _person(api_session, "Leaver", UserRole.member)
    for person in (rater, leaver):
        await _watch(api_session, film, person, date(2026, 12, 1))
        await _watch(api_session, film, person, date(2026, 12, 2))
    api_session.add(
        CollectionItem(
            id=uuid.uuid4(),
            movie_id=film.id,
            formats=["blu_ray"],
            listing_status="in_collection",
            added_by=leaver.id,
            added_at_utc=datetime(2026, 12, 3, 9, 0),
        )
    )
    await api_session.flush()

    async def home() -> tuple[int, list[str], object]:
        body = (await client.get("/api/v1/highlights")).json()
        row = next(r for r in body["mostRewatched"] if r["movieId"] == str(film.id))
        added = next(r for r in body["recentlyAdded"] if r["movieId"] == str(film.id))
        return row["viewings"], [p["personName"] for p in row["byPerson"]], added["addedBy"]

    viewings, names, added = await home()
    assert viewings == 4 and leaver.display_name in names
    assert added == leaver.display_name

    leaver.is_active = False
    await api_session.flush()
    assert await home() == (2, [rater.display_name], None)
