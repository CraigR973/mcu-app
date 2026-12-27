"""AS8 (CT60-03): a copy whose format changes is not shown the old format's disc page.

*Clear and Present Danger*, *Contagion* and *Shutter Island* were changed from Blu-ray to 4K and
kept a Blu-ray's specs, because the edit wrote the format and nothing else read it.

**The doors.** ``PUT /collection/{id}`` is the only one that changes a format: the edit form, the
"damaged" mark, and an edit made with no signal and replayed later all send it. The last test
reads the source and fails if another place starts writing one.
"""

from __future__ import annotations

import ast
import uuid
from collections.abc import AsyncIterator
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.main import app
from src.models.admin_action import AdminAction
from src.models.collection_item import CollectionItem
from src.models.profile import UserRole
from src.models.specs_backfill import SpecCandidate, SpecLookup
from src.services import health_checks
from src.services.specs.backfill import discs_to_search, looked_up_as
from src.services.specs.bluray_com import page_format
from tests.test_spec_backfill import (
    FIGHT_CLUB_PAGE,
    FIGHT_CLUB_UK,
    FakeBlurayCom,
    FakeBrave,
    _as,
    _disc,
    _film,
    _lookup,
    _paged,
    _person,
    _run,
    hit,
)
from tests.test_spec_backfill import db as db

BLU_RAY = "https://www.blu-ray.com/movies/Shutter-Island-Blu-ray/8130/"
UHD = "https://www.blu-ray.com/movies/Shutter-Island-4K-Blu-ray/280001/"
PATH = "/movies/Fight-Club-Blu-ray/6715/"
FROM_THE_PAGE = (
    "video_specs",
    "audio_specs",
    "special_features",
    "region_code",
    "release_label",
    "specs_source_url",
    "specs_fetched_at_utc",
)


@pytest.fixture(autouse=True)
def _clear() -> Any:
    yield
    app.dependency_overrides.clear()


@pytest.fixture
async def admin(db: AsyncSession) -> AsyncIterator[AsyncClient]:
    async with _as(db, await _person(db, UserRole.admin)) as client:
        yield client


async def _shutter_island(db: AsyncSession, **more: Any) -> tuple[CollectionItem, SpecLookup]:
    film = await _film(db, "Shutter Island", year=2010, tmdb_id=990_011_324)
    return await _paged(db, film, "done", page=BLU_RAY, **more)


async def _edit(client: AsyncClient, disc: CollectionItem, *formats: str, **more: Any) -> None:
    """The edit form as it is sent: every field it holds, the changed one among them."""
    body = {
        "formats": list(formats),
        "location": disc.location,
        "condition": disc.condition,
        "subCategory": disc.sub_category,
        "edition": disc.edition,
        "notes": disc.notes,
        **more,
    }
    response = await client.put(f"/api/v1/collection/{disc.id}", json=body)
    assert response.status_code == 200, response.text


async def _queued(db: AsyncSession, disc: CollectionItem) -> str | None:
    """The format the next batch would search the disc as, or ``None`` when it would not."""
    rows = await discs_to_search(db, limit=50)
    return next((row.format_code for row in rows if row.item_id == disc.id), None)


async def _change(db: AsyncSession, disc: CollectionItem) -> dict[str, Any]:
    entry = await db.scalar(select(AdminAction).where(AdminAction.target_id == str(disc.id)))
    assert entry is not None and entry.changes is not None
    return entry.changes


@pytest.mark.parametrize("chosen_by_a_person", [False, True])
async def test_a_change_of_format_forgets_the_page_and_looks_the_copy_up_again(
    db: AsyncSession, admin: AsyncClient, chosen_by_a_person: bool
) -> None:
    """Whoever chose the page: it was their answer about the Blu-ray."""
    person = (await _person(db, UserRole.admin)).id if chosen_by_a_person else None
    disc, lookup = await _shutter_island(db, decided_by=person)
    lookup_id = lookup.id
    assert await _queued(db, disc) is None

    await _edit(admin, disc, "4k_uhd")

    await db.refresh(disc)
    assert disc.formats == ["4k_uhd"]
    assert {name: getattr(disc, name) for name in FROM_THE_PAGE} == dict.fromkeys(FROM_THE_PAGE)
    assert await db.scalar(select(SpecLookup.id).where(SpecLookup.id == lookup_id)) is None
    assert (
        await db.scalar(select(SpecCandidate.id).where(SpecCandidate.lookup_id == lookup_id))
        is None
    )
    assert await _queued(db, disc) == "4k_uhd"
    assert await _change(db, disc) == {
        "formats": {"from": ["blu_ray"], "to": ["4k_uhd"]},
        "disc_page": {"from": BLU_RAY, "to": None},
    }


@pytest.mark.parametrize("fmt", ["dvd", "download"])
async def test_a_format_that_is_never_looked_up_loses_the_page_and_waits_for_nothing(
    db: AsyncSession, admin: AsyncClient, fmt: str
) -> None:
    disc, _ = await _shutter_island(db)
    await _edit(admin, disc, fmt)
    await db.refresh(disc)
    assert (disc.specs_source_url, disc.release_label) == (None, None)
    assert await _queued(db, disc) is None

    await _edit(admin, disc, "blu_ray")
    assert await _queued(db, disc) == "blu_ray", "and back again, as never searched"


@pytest.mark.parametrize(
    "formats", [("blu_ray",), ("blu_ray", "dvd"), ("dvd", "blu_ray"), ("download", "blu_ray")]
)
async def test_an_edit_that_leaves_what_is_looked_up_alone_keeps_the_page(
    db: AsyncSession, admin: AsyncClient, formats: tuple[str, ...]
) -> None:
    disc, lookup = await _shutter_island(db)
    await _edit(admin, disc, *formats, notes="In the attic")
    await db.refresh(disc)
    assert (disc.specs_source_url, disc.release_label) == (BLU_RAY, "Remake Pictures")
    assert (await _lookup(db, disc)).id == lookup.id
    assert "disc_page" not in await _change(db, disc)


async def test_a_disc_settled_as_having_no_uk_page_is_looked_up_as_the_new_format(
    db: AsyncSession, admin: AsyncClient
) -> None:
    film = await _film(db, "Shutter Island", year=2010, tmdb_id=990_011_324)
    disc, lookup = await _paged(db, film, "needs_you")
    lookup.status, lookup.note = "skipped", "No UK page."
    await db.commit()
    await _edit(admin, disc, "4k_uhd")
    assert await _queued(db, disc) == "4k_uhd"
    assert (await _change(db, disc))["disc_page"] == {"from": "No UK page.", "to": None}


async def test_a_disc_never_looked_up_only_changes_format(
    db: AsyncSession, admin: AsyncClient
) -> None:
    film = await _film(db, "Shutter Island", year=2010, tmdb_id=990_011_324)
    disc = await _disc(db, film, "blu_ray", edition="Boxed", region_code="B")
    await _edit(admin, disc, "4k_uhd")
    await db.refresh(disc)
    assert (disc.edition, disc.region_code) == ("Boxed", "B")
    assert await _change(db, disc) == {"formats": {"from": ["blu_ray"], "to": ["4k_uhd"]}}


async def _with_the_pages_edition(db: AsyncSession) -> CollectionItem:
    film = await _film(db, "Fight Club", year=1999, tmdb_id=990_000_550)
    disc = await _disc(db, film, "blu_ray")
    found = [hit(FIGHT_CLUB_UK, "Fight Club Blu-ray (MetalPak) (United Kingdom)")]
    await _run(db, FakeBrave({"Fight Club": found}), FakeBlurayCom({PATH: FIGHT_CLUB_PAGE}))
    await db.refresh(disc)
    assert (disc.edition, disc.edition_source) == ("MetalPak", "only_uk_edition")
    return disc


@pytest.mark.parametrize(
    ("sent", "kept"), [("MetalPak", None), ("Zavvi SteelBook", "Zavvi SteelBook"), (None, None)]
)
async def test_an_edition_typed_in_the_same_edit_stays_and_the_pages_own_goes(
    db: AsyncSession, admin: AsyncClient, sent: str | None, kept: str | None
) -> None:
    disc = await _with_the_pages_edition(db)
    await _edit(admin, disc, "4k_uhd", edition=sent)
    await db.refresh(disc)
    assert (disc.edition, disc.edition_source) == (kept, None)
    assert disc.specs_source_url is None


async def test_an_edition_typed_before_stays_too(db: AsyncSession, admin: AsyncClient) -> None:
    disc = await _with_the_pages_edition(db)
    disc.edition, disc.edition_source = "Zavvi SteelBook", None
    await db.commit()
    await _edit(admin, disc, "4k_uhd")
    await db.refresh(disc)
    assert disc.edition == "Zavvi SteelBook"


async def test_the_pages_own_name_typed_in_the_same_edit_is_the_copys_word(
    db: AsyncSession, admin: AsyncClient
) -> None:
    disc = await _with_the_pages_edition(db)
    disc.edition, disc.edition_source = "Zavvi SteelBook", None
    await db.commit()
    await _edit(admin, disc, "4k_uhd", edition="MetalPak")
    await db.refresh(disc)
    assert (disc.edition, disc.edition_source) == ("MetalPak", None)


async def test_a_page_edition_goes_when_the_page_can_no_longer_be_asked(
    db: AsyncSession, admin: AsyncClient
) -> None:
    """Its search result has gone, so only the disc says that a page named its edition."""
    disc = await _with_the_pages_edition(db)
    lookup = await _lookup(db, disc)
    await db.execute(delete(SpecCandidate).where(SpecCandidate.lookup_id == lookup.id))
    await db.commit()
    await _edit(admin, disc, "4k_uhd")
    await db.refresh(disc)
    assert (disc.edition, disc.edition_source) == (None, None)


# ---------------------------------------------------------------------------
# A batch already at work when the format changes
# ---------------------------------------------------------------------------


async def test_a_search_listed_before_the_change_is_not_made_for_the_old_format(
    db: AsyncSession,
) -> None:
    first = await _disc(
        db, await _film(db, "Fight Club", year=1999, tmdb_id=990_000_550), "blu_ray"
    )
    second = await _disc(db, await _film(db, "Heat", year=1995, tmdb_id=990_000_949), "blu_ray")
    discs = {"Fight Club": first, "Heat": second}

    class EditsTheOther(FakeBrave):
        async def search(self, query: str, *, count: int = 20, country: str = "GB") -> Any:
            found = await super().search(query, count=count, country=country)
            asked = "Heat" if "Heat" in query else "Fight Club"
            other = discs["Fight Club" if asked == "Heat" else "Heat"]
            await db.execute(
                update(CollectionItem).where(CollectionItem.id == other.id).values(formats=["dvd"])
            )
            return found

    brave = EditsTheOther()
    await _run(db, brave, FakeBlurayCom({}))
    assert len(brave.queries) == 1


@pytest.mark.parametrize("when", ["before its turn", "while its page is read"])
async def test_a_page_accepted_for_the_old_format_is_not_stored_on_the_new_one(
    db: AsyncSession, admin: AsyncClient, when: str
) -> None:
    """The edit forgets a lookup the batch has in hand. The page it was reading is dropped."""
    disc = await _disc(db, await _film(db, "Fight Club", year=1999, tmdb_id=990_000_550), "blu_ray")
    heat = await _disc(db, await _film(db, "Heat", year=1999, tmdb_id=990_000_949), "blu_ray")
    page = "https://www.blu-ray.com/movies/Heat-Blu-ray/7000/"
    for one, url, at in ((disc, FIGHT_CLUB_UK, 5), (heat, page, 4)):
        db.add(
            SpecLookup(
                id=uuid.uuid4(),
                collection_item_id=one.id,
                found_for="x",
                status="accepted",
                accepted_url=url,
                how="confirmed",
                decided_utc=datetime(2026, 9, 20) - timedelta(days=at),
                attempts=0,
            )
        )
    await db.commit()
    edited, trigger = (heat, PATH) if when == "before its turn" else (disc, PATH)

    class EditedMeanwhile(FakeBlurayCom):
        def client(self) -> httpx.AsyncClient:
            async def answer(request: httpx.Request) -> httpx.Response:
                if request.url.path == trigger:
                    await _edit(admin, edited, "4k_uhd")
                return self.handler(request)

            return httpx.AsyncClient(transport=httpx.MockTransport(answer))

    site = EditedMeanwhile({PATH: FIGHT_CLUB_PAGE, "/movies/Heat-Blu-ray/7000/": FIGHT_CLUB_PAGE})
    run = await _run(db, FakeBrave(), site)

    assert run.status == "finished", run.last_error
    assert (page in site.requested) is (edited is disc), "a forgotten lookup's page is not read"
    await db.refresh(edited)
    other = disc if edited is heat else heat
    await db.refresh(other)
    assert (edited.specs_source_url, edited.formats) == (None, ["4k_uhd"])
    assert other.specs_source_url is not None
    assert await _queued(db, edited) == "4k_uhd"


# ---------------------------------------------------------------------------
# The daily check: the same trouble by a way nobody thought of
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("url", "code"),
    [
        (BLU_RAY, "blu_ray"),
        (UHD, "4k_uhd"),
        ("https://www.blu-ray.com/movies/Avatar-3D-Blu-ray/1/", None),
        ("https://www.blu-ray.com/movies/Heat/2/", None),
        ("https://www.blu-ray.com/", None),
    ],
)
def test_a_page_says_its_format_in_its_address(url: str, code: str | None) -> None:
    assert page_format(url) == code


async def test_the_daily_check_names_a_copy_showing_another_formats_page(db: AsyncSession) -> None:
    now = datetime(2026, 12, 28, 8, 0)
    disc, lookup = await _shutter_island(db)
    [(key, said)] = await health_checks.check_page_formats(db, now)
    assert (key, said) == ("copies:page-format", None)

    disc.formats = ["4k_uhd", "blu_ray"]
    await db.commit()
    [(key, said)] = await health_checks.check_page_formats(db, now)
    assert said == "1 copy shows the disc details of another format: Shutter Island."

    lookup.decided_by = (await _person(db, UserRole.admin)).id
    await db.commit()
    assert await health_checks.check_page_formats(db, now) == [(key, None)], "a person's own call"


# ---------------------------------------------------------------------------
# The doors
# ---------------------------------------------------------------------------


def test_what_a_copy_is_looked_up_as() -> None:
    assert looked_up_as(["blu_ray", "4k_uhd"]) == "4k_uhd"
    assert looked_up_as(["dvd", "blu_ray"]) == "blu_ray"
    assert looked_up_as(["dvd", "download"]) is None
    assert looked_up_as([]) is None and looked_up_as(None) is None


def test_only_the_edit_route_writes_a_format_on_a_copy_that_exists() -> None:
    """A second door would need to forget the page too. ``_apply_fields`` is also how a copy is
    first made, which has no page. The two cinema services write a screening's and a trip's
    formats ("IMAX"), not a disc's."""
    src = Path(__file__).resolve().parents[1] / "src"
    writers = set()
    for path in src.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            targets = node.targets if isinstance(node, ast.Assign) else []
            if any(isinstance(t, ast.Attribute) and t.attr == "formats" for t in targets):
                writers.add(path.relative_to(src).as_posix())
            text = node.value if isinstance(node, ast.Constant) else ""
            if isinstance(text, str) and "UPDATE collection_items" in text and "formats" in text:
                writers.add(path.relative_to(src).as_posix())
            if (
                isinstance(node, ast.Call)
                and getattr(node.func, "attr", "") == "values"
                and any(keyword.arg == "formats" for keyword in node.keywords)
            ):
                writers.add(path.relative_to(src).as_posix())
    assert writers == {
        "routers/collection.py",
        "services/cinemas/store.py",
        "services/cinema_trips/trips.py",
    }
