"""Members can read the approved collection figures. Other financial fields stay private.

Plant a price, value, limit, shop price and deal, then walk every read route with a member token.
The test permits the approved prices on their intended routes only. A full-access token shows
that the other sentinels exist. Every read route is mapped so a new one needs an access decision.
"""

from __future__ import annotations

import json
import re
import types
import typing
import uuid
from collections.abc import AsyncIterator, Callable
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
import pytest
import pytest_asyncio
from fastapi.routing import APIRoute, iter_route_contexts
from httpx import ASGITransport, AsyncClient
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src import auth as auth_module
from src.auth import create_access_token, require_admin, require_full_access
from src.clock import utcnow
from src.database import get_db
from src.main import app
from src.member_view import MEMBER_HIDDEN_KEYS, emptied, redact
from src.models.box_set import BoxSet, BoxSetItem
from src.models.collection_item import CollectionItem
from src.models.deal import Deal
from src.models.movie import Movie
from src.models.price_check import PriceCheck
from src.models.profile import Profile, UserRole
from src.models.smart_collection import SmartCollection
from src.models.valuation import DiscValuation, ValuationRun
from src.models.wanted import Retailer, WantedItem
from src.routers.movies import get_tmdb_client
from src.services.ai.tools import execute_tool
from src.tmdb.client import TMDB_BASE_URL, TMDBClient
from tests.test_needs_you_api import api_session as api_session

PAID = "913.57"
LISTED = "824.69"
WORTH = "735.79"
WORTH_LOW = "700.11"
WORTH_HIGH = "777.13"
LIMIT = "646.81"
SHOP = "557.93"
DEAL = "468.37"
DEAL_WAS = "579.43"

#: Each sentinel once, as the answers would write it. None has a trailing zero, so a number
#: and a string spell it the same way.
SENTINELS = (PAID, LISTED, WORTH, WORTH_LOW, WORTH_HIGH, LIMIT, SHOP, DEAL, DEAL_WAS)

#: The film the fake TMDB knows (`tests/outside_world/catalogue.py`), so the routes that ask
#: TMDB about the owned film get an answer.
OWNED_TMDB_ID = 1001

#: Whole pages of money: a member is refused them (403) and never reads them.
FULL_ACCESS_READS = frozenset(
    {
        "/api/v1/collection/value",
        "/api/v1/deals",
        "/api/v1/deals/count",
        "/api/v1/ebay/account",
        "/api/v1/ebay/account/watching",
        "/api/v1/ebay/account/selling",
        "/api/v1/ebay/targets",
        "/api/v1/export/collection.csv",
        "/api/v1/export/collection.json",
        "/api/v1/export/collection.html",
        "/api/v1/retailers",
    }
)


class Skip:
    """A read the walk does not call, and why. Each reason is one the walk cannot check."""

    def __init__(self, reason: str) -> None:
        self.reason = reason


BINARY = Skip("an image's bytes, not JSON; nothing in it is money")
STREAM = Skip(
    "a stream of the movie night's own events; it carries no money and the filter passes "
    "streams untouched"
)

#: Every read a member may call: the URL the walk asks (with the scene's ids filled in) and the
#: status it must answer, or why it is not asked. ``{movie}`` is the owned film, ``{copy}`` its
#: priced copy, ``{wanted_movie}`` the wanted film, ``{box}`` a box set holding the copy,
#: ``{smart}`` the member's smart collection, ``{mark}`` the full-access person and ``{nobody}``
#: an id nothing has, for detail routes whose answer models hold no money (checked by
#: :func:`test_only_the_member_price_views_name_collection_money`).
MEMBER_READS: dict[str, tuple[str, int] | Skip] = {
    "/api/v1/activity": ("/api/v1/activity", 200),
    "/api/v1/ai/conversations": ("/api/v1/ai/conversations", 200),
    "/api/v1/ai/conversations/{conversation_id}": ("/api/v1/ai/conversations/{nobody}", 404),
    "/api/v1/ai/history": ("/api/v1/ai/history", 200),
    "/api/v1/ai/settings": ("/api/v1/ai/settings", 200),
    "/api/v1/ai/status": ("/api/v1/ai/status", 200),
    "/api/v1/ai/tools": ("/api/v1/ai/tools", 200),
    "/api/v1/ai/usage": ("/api/v1/ai/usage", 200),
    "/api/v1/attention/mine": ("/api/v1/attention/mine", 200),
    "/api/v1/auth/me": ("/api/v1/auth/me", 200),
    "/api/v1/collection/value/summary": ("/api/v1/collection/value/summary", 200),
    "/api/v1/box-sets": ("/api/v1/box-sets", 200),
    "/api/v1/box-sets/{box_set_id}": ("/api/v1/box-sets/{box}", 200),
    "/api/v1/brand/heroes/{hero}": BINARY,
    "/api/v1/calendar": ("/api/v1/calendar", 200),
    "/api/v1/calendar/month": ("/api/v1/calendar/month?month={month}", 200),
    "/api/v1/cinema-trips": ("/api/v1/cinema-trips", 200),
    "/api/v1/cinema-trips/people": ("/api/v1/cinema-trips/people", 200),
    "/api/v1/cinema-trips/{trip_id}": ("/api/v1/cinema-trips/{nobody}", 404),
    "/api/v1/cinemas/films": ("/api/v1/cinemas/films", 200),
    "/api/v1/cinemas/films/{key}": ("/api/v1/cinemas/films/tmdb-{nobody_tmdb}", 404),
    "/api/v1/cinemas/programme": ("/api/v1/cinemas/programme", 200),
    "/api/v1/collection/duplicate-check": (
        "/api/v1/collection/duplicate-check?tmdbId={tmdb}",
        200,
    ),
    "/api/v1/collection/facets": ("/api/v1/collection/facets", 200),
    "/api/v1/collection/stats": ("/api/v1/collection/stats", 200),
    "/api/v1/collection/{item_id}/photos": ("/api/v1/collection/{copy}/photos", 200),
    "/api/v1/discover/new-releases": ("/api/v1/discover/new-releases", 200),
    "/api/v1/films/tmdb/{tmdb_id}": ("/api/v1/films/tmdb/{tmdb}", 200),
    "/api/v1/highlights": ("/api/v1/highlights", 200),
    "/api/v1/identify/films/{movie_id}/search": (
        "/api/v1/identify/films/{movie}/search?query=Lighthouse",
        200,
    ),
    "/api/v1/insights/completion": ("/api/v1/insights/completion", 200),
    "/api/v1/insights/completion/{set_id}": ("/api/v1/insights/completion/{nobody}", 404),
    "/api/v1/loans": ("/api/v1/loans", 200),
    "/api/v1/memories/on-this-day": ("/api/v1/memories/on-this-day", 200),
    "/api/v1/memories/rewatch-suggestions": ("/api/v1/memories/rewatch-suggestions", 200),
    "/api/v1/movie-list": ("/api/v1/movie-list?nightId={nobody}", 404),
    "/api/v1/movie-list/ideas": ("/api/v1/movie-list/ideas?nightId={nobody}", 404),
    "/api/v1/watchlists": ("/api/v1/watchlists", 200),
    "/api/v1/watchlists/{watchlist_id}": ("/api/v1/watchlists/{nobody}", 404),
    "/api/v1/movie-night": ("/api/v1/movie-night", 200),
    "/api/v1/movie-night/{session_id}": ("/api/v1/movie-night/{nobody}", 404),
    "/api/v1/movie-night/{session_id}/copy": ("/api/v1/movie-night/{nobody}/copy", 404),
    "/api/v1/movie-night/{session_id}/events": STREAM,
    "/api/v1/movies": ("/api/v1/movies", 200),
    "/api/v1/movies/{movie_id}": ("/api/v1/movies/{movie}", 200),
    "/api/v1/movies/{movie_id}/candidates": ("/api/v1/movies/{movie}/candidates", 200),
    "/api/v1/movies/{movie_id}/copies": ("/api/v1/movies/{movie}/copies", 200),
    "/api/v1/movies/{movie_id}/recommendations": ("/api/v1/movies/{movie}/recommendations", 200),
    "/api/v1/movies/{movie_id}/streaming": ("/api/v1/movies/{movie}/streaming", 200),
    "/api/v1/nav/sections": ("/api/v1/nav/sections", 200),
    "/api/v1/needs-you": ("/api/v1/needs-you", 200),
    "/api/v1/needs-you/reviews": ("/api/v1/needs-you/reviews", 200),
    "/api/v1/needs-you/reviews/{review_id}": ("/api/v1/needs-you/reviews/{nobody}", 404),
    "/api/v1/notifications": ("/api/v1/notifications", 200),
    "/api/v1/notifications/preferences": ("/api/v1/notifications/preferences", 200),
    "/api/v1/notifications/subscriptions": ("/api/v1/notifications/subscriptions", 200),
    "/api/v1/notifications/vapid-key": ("/api/v1/notifications/vapid-key", 200),
    "/api/v1/people/{profile_id}": ("/api/v1/people/{mark}", 200),
    "/api/v1/photos/{photo_id}": BINARY,
    "/api/v1/profile-photos/{profile_id}": BINARY,
    "/api/v1/search": ("/api/v1/search?q=Lighthouse", 200),
    "/api/v1/search/beyond": ("/api/v1/search/beyond?q=Lighthouse", 200),
    "/api/v1/smart-collections": ("/api/v1/smart-collections", 200),
    "/api/v1/smart-collections/{collection_id}/results": (
        "/api/v1/smart-collections/{smart}/results",
        200,
    ),
    "/api/v1/tmdb/search": ("/api/v1/tmdb/search?q=Lighthouse", 200),
    "/api/v1/wanted": ("/api/v1/wanted", 200),
    "/api/v1/watch-history/import": ("/api/v1/watch-history/import", 200),
    "/api/v1/watch-history/status": ("/api/v1/watch-history/status", 200),
    "/api/v1/watch-log": ("/api/v1/watch-log", 200),
}

#: Reads with no sign-in at all. None of them reads the collection.
PUBLIC_READS: dict[str, tuple[str, int] | Skip] = {
    "/api/v1/calendar.ics": Skip("a release calendar for a phone's calendar app; no prices"),
    "/api/v1/ebay/account-deletion": Skip("eBay's deletion challenge, an echo of its own code"),
    "/api/v1/health": ("/api/v1/health", 200),
    "/api/v1/health/ready": ("/api/v1/health/ready", 200),
}

#: Field names in a member's answers that look like money and are not, or are money that is
#: not the collection's. Each is pinned with its reason; anything else that looks like money
#: fails :func:`test_only_the_member_price_views_name_collection_money` until it is classified.
NOT_THE_COLLECTIONS_MONEY = {
    "value": "a review's answer choice (Needs you), not an amount",
    "dealsEnabled": "a notification switch; the member's settings screen does not show it",
    "dealsWantedOnly": "a notification switch; the member's settings screen does not show it",
    "costUsd": "the assistant's running cost, shown only on the admin's AI settings page",
    "costCapUsd": "the assistant's daily ceiling, shown only on the admin's AI settings page",
    "dailyCostCapUsd": "the assistant's daily ceiling, set only on the admin's AI settings page",
}

_MONEY_WORDS = frozenset(
    {
        "price",
        "prices",
        "priced",
        "paid",
        "cost",
        "spent",
        "spend",
        "worth",
        "budget",
        "value",
        "valuation",
        "valued",
        "valuable",
        "estimate",
        "pence",
        "cents",
        "usd",
        "gbp",
        "bid",
        "bids",
        "saving",
        "discount",
        "deal",
        "deals",
        "rrp",
        "amount",
        "median",
    }
)


def _words(name: str) -> set[str]:
    """``purchasePrice`` → {"purchase", "price"}; ``costUSD`` → {"cost", "usd"}."""
    return {word.lower() for word in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", name)}


def _gated(dependant: Any, gates: set[Callable[..., Any]]) -> bool:
    return any(dep.call in gates or _gated(dep, gates) for dep in dependant.dependencies)


def _signs_in(dependant: Any) -> bool:
    from src.auth import get_current_user

    return any(dep.call is get_current_user or _signs_in(dep) for dep in dependant.dependencies)


def read_routes() -> dict[str, str]:
    """Each GET path and who may read it: "admin", "full", "member" or "public"."""
    found: dict[str, str] = {}
    for context in iter_route_contexts(app.routes):
        route = context.original_route
        if not isinstance(route, APIRoute) or "GET" not in (context.methods or route.methods):
            continue
        dependant = getattr(context, "dependant", None) or route.dependant
        if _gated(dependant, {require_admin}):
            found[context.path] = "admin"
        elif _gated(dependant, {require_full_access}):
            found[context.path] = "full"
        elif _signs_in(dependant):
            found[context.path] = "member"
        else:
            found[context.path] = "public"
    return found


def _models(annotation: Any) -> list[type[BaseModel]]:
    origin = typing.get_origin(annotation)
    if origin is not None or isinstance(annotation, types.UnionType):
        return [model for arg in typing.get_args(annotation) for model in _models(arg)]
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return [annotation]
    return []


def _money_fields(
    model: type[BaseModel],
    path: str,
    seen: frozenset[type],
    allowed: frozenset[str] = frozenset(),
) -> list[str]:
    if model in seen:
        return []
    found: list[str] = []
    for name, field in model.model_fields.items():
        key = field.alias or name
        if key in MEMBER_HIDDEN_KEYS:
            continue
        field_path = f"{path}.{key}"
        if (
            _words(key) & _MONEY_WORDS
            and key not in NOT_THE_COLLECTIONS_MONEY
            and field_path not in allowed
        ):
            found.append(field_path)
        for inner in _models(field.annotation):
            found += _money_fields(inner, field_path, seen | {model}, allowed)
    return found


# ---------------------------------------------------------------------------
# The map
# ---------------------------------------------------------------------------


def test_every_read_route_is_mapped() -> None:
    routes = read_routes()
    member = {path for path, who in routes.items() if who == "member"}
    public = {path for path, who in routes.items() if who == "public"}
    full = {path for path, who in routes.items() if who == "full"}
    assert sorted(member - set(MEMBER_READS)) == [], (
        "a member may read these: add each to MEMBER_READS with a URL the walk can ask, or "
        "make it FullAccessUser and add it to FULL_ACCESS_READS"
    )
    assert sorted(set(MEMBER_READS) - member) == [], (
        "MEMBER_READS names routes a member cannot read"
    )
    assert public == set(PUBLIC_READS)
    assert full == FULL_ACCESS_READS
    # AT2: the list and its ideas, less a night's own list of candidates. AU2: watchlists.
    assert (len(member), len(public), len(full)) == (69, 4, 11)


def test_only_the_member_price_views_name_collection_money() -> None:
    allowed_by_route = {
        "/api/v1/movies/{movie_id}/copies": frozenset(
            {".memberPrices", ".memberPrices.paid", ".memberPrices.estimatedValue"}
        ),
        "/api/v1/collection/value/summary": frozenset({".pricedDiscs"}),
    }
    leaks: list[str] = []
    for context in iter_route_contexts(app.routes):
        route = context.original_route
        if not isinstance(route, APIRoute) or context.path not in {**MEMBER_READS, **PUBLIC_READS}:
            continue
        for model in _models(route.response_model):
            found = _money_fields(
                model, "", frozenset(), allowed_by_route.get(context.path, frozenset())
            )
            leaks += [f"{context.path} {field}" for field in found]
    assert leaks == [], (
        "a member could read these money fields: add the key to MEMBER_HIDDEN_KEYS "
        f"(src/member_view.py) or, if it is not the collection's money, to "
        f"NOT_THE_COLLECTIONS_MONEY with its reason: {leaks}"
    )


def test_no_answer_to_a_members_write_names_money() -> None:
    """The writes a member may call answer without money too; the filter would empty it anyway."""
    leaks: list[str] = []
    checked = 0
    for context in iter_route_contexts(app.routes):
        route = context.original_route
        if not isinstance(route, APIRoute):
            continue
        if not (context.methods or route.methods) - {"GET", "HEAD"}:
            continue
        dependant = getattr(context, "dependant", None) or route.dependant
        if _gated(dependant, {require_admin, require_full_access}):
            continue
        checked += 1
        for model in _models(route.response_model):
            leaks += [f"{context.path} {field}" for field in _money_fields(model, "", frozenset())]
    assert leaks == []
    # AJ1's 39 signed-in writes, its 4 public ones, AJ3's 2 setup calls, AJ4's 3 import calls,
    # AL4's 3 answers to a movie night, AL5's new time for one and stars for a viewing, and AN1's
    # 2 ticket calls on a cinema trip.
    # AT2 (#474) swapped a night's three picking writes for the list's two. AU2 (#475): removing
    # from a watchlist, copying a night, and a watchlist's three.
    # AV2 (#479): leaving one.
    assert checked == 59


def test_a_hidden_field_keeps_the_shape_the_web_parses() -> None:
    assert emptied([1, 2]) == []
    assert emptied(3) == 0
    assert emptied(2.5) == 0
    assert emptied("9.99") is None
    assert emptied({"price": "1"}) is None
    assert emptied(True) is None
    nested = {"copies": [{"purchasePrice": "1.00", "title": "Heat", "valuation": {"price": "2"}}]}
    assert redact(nested) == {
        "copies": [{"purchasePrice": None, "title": "Heat", "valuation": None}]
    }


# ---------------------------------------------------------------------------
# The walk
# ---------------------------------------------------------------------------


class Scene:
    def __init__(
        self,
        api_session: AsyncSession,
        member: Profile,
        mark: Profile,
        ids: dict[str, str],
    ) -> None:
        self.db = api_session
        self.member = member
        self.mark = mark
        self.ids = ids

    def client(self, person: Profile) -> AsyncClient:
        token = create_access_token(person.id, person.role)
        return AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
            headers={"Authorization": f"Bearer {token}"},
        )


def _fake_tmdb(directory: Path) -> TMDBClient:
    from tests.outside_world.core import World
    from tests.outside_world.tmdb import handle

    world = World(directory)
    client = TMDBClient(read_token="test-token", rate=1000.0)
    client._client = httpx.AsyncClient(
        base_url=TMDB_BASE_URL,
        transport=httpx.MockTransport(lambda request: handle(request, world)),
    )
    return client


async def _person(db: AsyncSession, role: UserRole, name: str) -> Profile:
    person = Profile(
        id=uuid.uuid4(),
        display_name=f"AJ2 {name} {uuid.uuid4().hex[:8]}",
        pin_hash=None,
        role=role,
    )
    db.add(person)
    await db.flush()
    return person


async def _film(db: AsyncSession, title: str, tmdb_id: int | None) -> Movie:
    movie = Movie(
        id=uuid.uuid4(),
        tmdb_id=tmdb_id,
        title=title,
        original_title=title,
        media_type="film",
        year=1994,
        genre_ids=[18],
        poster_path="/poster.jpg",
    )
    db.add(movie)
    await db.flush()
    return movie


@pytest_asyncio.fixture
async def scene(
    api_session: AsyncSession, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[Scene]:
    # A real token, so the member is found by the real `get_current_user`, which marks them.
    monkeypatch.setattr(auth_module.settings, "jwt_access_secret", "aj2-access-secret-" + "x" * 32)
    db = api_session
    now = utcnow()
    member = await _person(db, UserRole.member, "Member")
    mark = await _person(db, UserRole.viewer, "Mark")

    owned = await _film(db, "The Lighthouse Keeper", OWNED_TMDB_ID)
    copy = CollectionItem(
        id=uuid.uuid4(),
        movie_id=owned.id,
        formats=["blu_ray"],
        location="Front 2nd shelf",
        section="Front",
        shelf="2nd",
        condition="good",
        purchase_price=Decimal(PAID),
        purchase_date=date(2024, 3, 9),
        listing_price=Decimal(LISTED),
    )
    db.add(copy)
    db.add(
        DiscValuation(
            id=uuid.uuid4(),
            movie_id=owned.id,
            format_code="blu_ray",
            status="priced",
            price=Decimal(WORTH),
            currency="GBP",
            sample_size=5,
            condition_label="Used",
            value_basis="used_quartile",
            low=Decimal(WORTH_LOW),
            high=Decimal(WORTH_HIGH),
            used_median=Decimal(WORTH),
            used_count=5,
            new_count=0,
            basis="current asking prices",
            search_query="The Lighthouse Keeper Blu-ray",
            checked_utc=now - timedelta(days=3),
            found_for=f"film:{OWNED_TMDB_ID}",
        )
    )
    box = BoxSet(id=uuid.uuid4(), name="AJ2 Sentinel Box")
    db.add(box)
    await db.flush()
    db.add(BoxSetItem(box_set_id=box.id, collection_item_id=copy.id))

    wanted_film = await _film(db, "Night Train to Lisbon Docks", 1002)
    want = WantedItem(
        id=uuid.uuid4(),
        movie_id=wanted_film.id,
        preferred_format="blu_ray",
        max_price=Decimal(LIMIT),
        currency="GBP",
        is_active=True,
    )
    retailer = Retailer(
        id=uuid.uuid4(),
        name="AJ2 Sentinel Shop",
        base_url="https://93.184.216.34",
        search_url_template="https://93.184.216.34/search?q={query}",
        scraper_config={"title": "a.title", "price": ".price", "url": "a.title"},
        scraper_type="generic_css",
        scrape_frequency="daily",
        enabled=True,
    )
    db.add_all([want, retailer])
    await db.flush()
    db.add(
        PriceCheck(
            id=uuid.uuid4(),
            wanted_id=want.id,
            retailer_id=retailer.id,
            retailer_name_snapshot=retailer.name,
            price=Decimal(SHOP),
            currency="GBP",
            title_snapshot="Night Train to Lisbon Docks [Blu-ray]",
            url="https://93.184.216.34/p/night-train",
            notification_sent=False,
            checked_at=now - timedelta(hours=1),
        )
    )
    db.add(
        Deal(
            id=uuid.uuid4(),
            retailer_id=retailer.id,
            retailer_name_snapshot=retailer.name,
            movie_id=wanted_film.id,
            tmdb_id=1002,
            title_snapshot="Night Train to Lisbon Docks [Blu-ray]",
            url="https://93.184.216.34/p/night-train-deal",
            format_code="blu_ray",
            price=Decimal(DEAL),
            was_price=Decimal(DEAL_WAS),
            currency="GBP",
            first_seen_at_utc=now - timedelta(hours=2),
            last_seen_at_utc=now - timedelta(hours=1),
        )
    )
    smart = SmartCollection(id=uuid.uuid4(), user_id=member.id, name="AJ2 Everything", filters={})
    db.add(smart)
    await db.flush()

    tmdb = _fake_tmdb(tmp_path)

    async def override_db() -> AsyncIterator[AsyncSession]:
        yield db

    async def override_tmdb() -> AsyncIterator[TMDBClient]:
        yield tmdb

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_tmdb_client] = override_tmdb
    ids = {
        "movie": str(owned.id),
        "copy": str(copy.id),
        "wanted_movie": str(wanted_film.id),
        "box": str(box.id),
        "smart": str(smart.id),
        "mark": str(mark.id),
        "nobody": str(uuid.uuid4()),
        "nobody_tmdb": "987654321",
        "tmdb": str(OWNED_TMDB_ID),
        "month": now.strftime("%Y-%m"),
    }
    try:
        yield Scene(db, member, mark, ids)
    finally:
        app.dependency_overrides.clear()
        assert tmdb._client is not None
        await tmdb._client.aclose()


def _asked(reads: dict[str, tuple[str, int] | Skip], ids: dict[str, str]) -> list[tuple[str, int]]:
    return [
        (entry[0].format(**ids), entry[1])
        for entry in reads.values()
        if not isinstance(entry, Skip)
    ]


async def test_a_member_reads_only_approved_money_on_each_route(scene: Scene) -> None:
    wrong_status: list[str] = []
    leaks: list[str] = []
    allowed_by_url = {
        f"/api/v1/movies/{scene.ids['movie']}/copies": {PAID, WORTH},
        "/api/v1/collection/value/summary": {WORTH},
    }
    async with scene.client(scene.member) as client:
        for url, expected in _asked({**MEMBER_READS, **PUBLIC_READS}, scene.ids):
            response = await client.get(url)
            if response.status_code != expected:
                wrong_status.append(f"{url}: {response.status_code} (expected {expected})")
            allowed = allowed_by_url.get(url, set())
            found = [
                sentinel
                for sentinel in SENTINELS
                if sentinel in response.text and sentinel not in allowed
            ]
            if found:
                leaks.append(f"{url}: {found}")
    assert leaks == [], f"a member was shown money: {leaks}"
    assert wrong_status == [], wrong_status


async def test_full_access_reads_every_sentinel_on_the_same_scene(scene: Scene) -> None:
    """The control: each sentinel is there to be found, so the member's walk proves the filter."""
    seen: set[str] = set()
    async with scene.client(scene.mark) as client:
        for url, _expected in _asked(MEMBER_READS, scene.ids):
            response = await client.get(url)
            seen |= {sentinel for sentinel in SENTINELS if sentinel in response.text}
        deals = await client.get("/api/v1/deals")
        seen |= {sentinel for sentinel in SENTINELS if sentinel in deals.text}
        nav = (await client.get("/api/v1/nav/sections")).json()
        stats = (await client.get("/api/v1/collection/stats")).json()
    assert seen == set(SENTINELS)
    assert nav["deals"] >= 1
    assert stats["itemsWithPrice"] >= 1
    assert stats["spendOverTime"] != []


async def test_a_members_answers_keep_their_shape_with_the_money_emptied(scene: Scene) -> None:
    async with scene.client(scene.member) as client:
        copies = (await client.get(f"/api/v1/movies/{scene.ids['movie']}/copies")).json()
        wanted = (await client.get("/api/v1/wanted")).json()
        nav = (await client.get("/api/v1/nav/sections")).json()
        stats = (await client.get("/api/v1/collection/stats")).json()
        highlights = (await client.get("/api/v1/highlights")).json()
    assert [(c["purchasePrice"], c["listingPrice"], c["valuation"]) for c in copies] == [
        (None, None, None)
    ]
    assert copies[0]["memberPrices"] == {"paid": PAID, "estimatedValue": WORTH, "currency": "GBP"}
    assert copies[0]["formats"] == ["blu_ray"]  # the rest of the copy is still there
    sentinel_want = [w for w in wanted["items"] if w["movieId"] == scene.ids["wanted_movie"]]
    assert [(w["maxPrice"], w["shopPrices"]) for w in sentinel_want] == [(None, [])]
    assert nav["deals"] == 0
    assert (stats["itemsWithPrice"], stats["spendOverTime"]) == (0, [])
    assert stats["totalItems"] >= 1
    assert highlights["mostValuable"] == []


async def test_member_collection_value_is_a_signed_in_read_without_run_controls(
    scene: Scene,
) -> None:
    now = utcnow()
    run = ValuationRun(
        trigger="job",
        status="running",
        started_utc=now - timedelta(days=1),
        heartbeat_utc=now - timedelta(days=1),
        budget=1,
    )
    scene.db.add(run)
    await scene.db.flush()
    path = "/api/v1/collection/value"
    async with scene.client(scene.member) as member:
        summary = await member.get(f"{path}/summary")
        assert summary.status_code == 200
        assert (await member.post(f"{path}/refresh")).status_code == 403
        assert (await member.post(f"{path}/sales/refresh")).status_code == 403
        copy = await member.put(
            f"/api/v1/collection/{scene.ids['copy']}",
            json={"formats": ["blu_ray"], "purchasePrice": "10.00"},
        )
        assert copy.status_code == 403
    await scene.db.refresh(run)
    assert run.status == "running"
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as anonymous:
        assert (await anonymous.get(f"{path}/summary")).status_code == 401
        assert (
            await anonymous.get(f"/api/v1/movies/{scene.ids['movie']}/copies")
        ).status_code == 401
    async with scene.client(scene.mark) as full:
        response = await full.get(path)
    assert response.status_code == 200
    full_value = response.json()
    # AS3 (MK61-07): the member's estimate carries its dates, the full answer's own.
    assert summary.json() == {
        key: full_value[key]
        for key in (
            "total",
            "currency",
            "discs",
            "pricedDiscs",
            "salesBackedDiscs",
            "checkedFrom",
            "checkedTo",
        )
    }
    assert summary.json()["checkedFrom"] is not None
    assert summary.json()["checkedTo"] is not None
    assert Decimal(summary.json()["total"]) >= Decimal(WORTH)


async def test_a_member_is_refused_every_page_of_money(scene: Scene) -> None:
    async with scene.client(scene.member) as client:
        answers = {url: await client.get(url) for url in sorted(FULL_ACCESS_READS)}
    assert {url: response.status_code for url, response in answers.items()} == {
        url: 403 for url in FULL_ACCESS_READS
    }
    assert all("full access" in response.json()["detail"] for response in answers.values())


async def test_full_access_answers_pass_untouched(scene: Scene) -> None:
    async with scene.client(scene.mark) as client:
        copies = (await client.get(f"/api/v1/movies/{scene.ids['movie']}/copies")).json()
    assert (copies[0]["purchasePrice"], copies[0]["listingPrice"]) == (PAID, LISTED)
    assert copies[0]["valuation"]["price"] == WORTH


async def test_a_member_still_reads_money_free_answers_byte_for_byte(scene: Scene) -> None:
    """The filter rewrites only an answer that has a hidden field; the rest pass as written."""
    async with scene.client(scene.member) as member, scene.client(scene.mark) as mark:
        mine = await member.get(f"/api/v1/movies/{scene.ids['movie']}")
        theirs = await mark.get(f"/api/v1/movies/{scene.ids['movie']}")
    assert mine.status_code == theirs.status_code == 200
    assert json.loads(mine.content) == json.loads(theirs.content)


# ---------------------------------------------------------------------------
# The assistant
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("tool", "tool_input"),
    [
        ("list_wanted", {}),
        ("search_collection", {"query": "Lighthouse"}),
        ("browse_collection", {}),
        ("collection_stats", {}),
    ],
)
async def test_the_assistants_read_tools_leave_money_out_for_a_member(
    scene: Scene, tool: str, tool_input: dict[str, Any]
) -> None:
    told = await execute_tool(tool, tool_input, user=scene.member, db=scene.db)
    assert told.ok, told.text
    assert [sentinel for sentinel in SENTINELS if sentinel in told.text] == []


async def test_the_assistant_still_tells_full_access_a_wants_limit(scene: Scene) -> None:
    told = await execute_tool("list_wanted", {}, user=scene.mark, db=scene.db)
    assert told.ok, told.text
    assert LIMIT in told.text
    member_told = await execute_tool("list_wanted", {}, user=scene.member, db=scene.db)
    assert '"maxPrice": null' in member_told.text
