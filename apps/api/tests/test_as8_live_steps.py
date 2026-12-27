"""AS8's three live writes, planned and applied on rows really committed to the test database.

The steps are the shipped ones (``src/live_steps/as8_*``), read by name as the command reads
them. Each plan must be the rows meant and no other, apply through the wrapper, and leave
nothing for a second plan. The disc pages, the one that deletes, is put back from its snapshot.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import delete, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from src.live_steps import as8_box_labels, as8_format_pages, as8_refresh_sets
from src.models.collection_item import CollectionItem
from src.models.completion_set import CompletionSet
from src.models.movie import Movie, MovieCredit
from src.models.specs_backfill import SpecCandidate, SpecLookup
from src.services import live_write as service
from src.services.completion import owned_but_missing
from src.services.live_write import Refused, Step, plan
from src.services.specs.backfill import discs_to_search, pages_of_another_format
from src.tmdb.models import PersonMovieCredits
from tests.test_completion_sets import FakePersonClient, _credit
from tests.test_live_write import World, _saved, go
from tests.test_live_write import world as world

MARK = "AS8 step "
BOX = "AS8 step Box Set"
PERSON = (9_000_901, "AS8 step Director")


@pytest_asyncio.fixture
async def rows(world: World) -> AsyncIterator[World]:
    """The world the wrapper's own tests use, cleared of what a test here adds to it."""
    try:
        yield world
    finally:
        films = select(Movie.id).where(Movie.title.like(f"{MARK}%")).scalar_subquery()
        await world.run(
            text("SET LOCAL app.permanent_delete = 'on'"),
            delete(CollectionItem).where(CollectionItem.movie_id.in_(films)),
            delete(CompletionSet).where(CompletionSet.set_name.like(f"{MARK}%")),
            delete(Movie).where(Movie.title.like(f"{MARK}%")),
        )


async def _copy(world: World, title: str, fmt: str, **fields: Any) -> uuid.UUID:
    film, disc = uuid.uuid4(), uuid.uuid4()
    async with AsyncSession(world.engine) as db:
        db.add(
            Movie(
                id=film,
                tmdb_id=film.int % 10**9,
                title=MARK + title,
                original_title=title,
                year=2010,
                runtime_minutes=137,
            )
        )
        await db.flush()
        db.add(CollectionItem(id=disc, movie_id=film, formats=[fmt], **fields))
        await db.commit()
    return disc


async def _of(world: World, step: Step) -> list[service.Row]:
    return list((await plan(world.engine, step)).rows)


async def test_the_box_labels_step_clears_the_boxes_that_disagree_and_only_those(
    rows: World,
) -> None:
    page = "https://www.blu-ray.com/movies/F-Blu-ray/1/"
    bond = [
        await _copy(rows, f"Bond {n}", "blu_ray", sub_category=BOX, release_label=label)
        for n, label in enumerate(("Fox", "Fox", "Warner Bros."))
    ]
    kept = [
        await _copy(rows, "No label", "blu_ray", sub_category=BOX, specs_source_url=page),
        await _copy(rows, "Agrees", "blu_ray", sub_category="AS8 Hammer Set", release_label="A"),
        await _copy(rows, "No box", "blu_ray", release_label="Arrow"),
    ]
    step = as8_box_labels.STEP
    planned = await _of(rows, step)
    assert {row.key[0] for row in planned} == set(bond)
    assert {row.table for row in planned} == {"collection_items"}
    assert all(row.after == {"release_label": None} for row in planned)
    assert {row.label for row in planned} == {f"{MARK}Bond {n} · {BOX}" for n in range(3)}

    await go(rows, step)

    async with AsyncSession(rows.engine) as db:
        labels = dict(
            (
                await db.execute(
                    select(CollectionItem.id, CollectionItem.release_label).where(
                        CollectionItem.id.in_([*bond, *kept])
                    )
                )
            )
            .tuples()
            .all()
        )
    assert [labels[disc] for disc in bond] == [None, None, None]
    assert [labels[disc] for disc in kept] == [None, "A", "Arrow"]
    assert await _of(rows, step) == []


async def _paged(world: World, title: str, fmt: str, slug: str) -> uuid.UUID:
    url = f"https://www.blu-ray.com/movies/{slug}/8130/"
    disc = await _copy(
        world,
        title,
        fmt,
        sub_category="Thriller",
        notes="Kept",
        release_label="Paramount Pictures",
        region_code="B",
        video_specs={"codec": "MPEG-4 AVC"},
        audio_specs=[{"language": "English"}],
        special_features=["Commentary"],
        specs_source_url=url,
        specs_fetched_at_utc=datetime(2026, 9, 24, 2, 0),
    )
    async with AsyncSession(world.engine) as db:
        lookup = SpecLookup(
            id=uuid.uuid4(),
            collection_item_id=disc,
            found_for="x",
            status="done",
            accepted_url=url,
            how="auto",
            attempts=0,
        )
        db.add(lookup)
        await db.flush()
        db.add(
            SpecCandidate(
                id=uuid.uuid4(),
                lookup_id=lookup.id,
                url=url,
                title=f"{title} Blu-ray (United Kingdom)",
                rank=0,
                matches=True,
                origin="search",
            )
        )
        await db.commit()
    return disc


async def test_the_format_pages_step_puts_the_copies_back_in_the_queue_and_can_be_put_back(
    rows: World, tmp_path: Path
) -> None:
    wrong = await _paged(rows, "Shutter Island", "4k_uhd", "Shutter-Island-Blu-ray")
    right = await _paged(rows, "Contagion", "blu_ray", "Contagion-Blu-ray")
    step = as8_format_pages.STEP
    planned = await _of(rows, step)
    assert sorted(row.table for row in planned) == [
        "collection_items",
        "spec_candidates",
        "spec_lookups",
    ]
    assert {row.label for row in planned} == {f"{MARK}Shutter Island"}
    [copy] = [row for row in planned if row.table == "collection_items"]
    assert copy.key == (wrong,)
    assert copy.after is not None and set(copy.after.values()) == {None}
    assert set(copy.after) == {
        "video_specs",
        "audio_specs",
        "special_features",
        "region_code",
        "release_label",
        "specs_source_url",
        "specs_fetched_at_utc",
    }
    file = await _saved(rows, step, tmp_path / "pages.json")

    await go(rows, step)

    async def state() -> tuple[set[uuid.UUID], int, str | None]:
        async with AsyncSession(rows.engine) as db:
            waiting = {row.item_id for row in await discs_to_search(db, limit=50)}
            results = await db.scalar(
                select(func.count(SpecCandidate.id)).where(
                    SpecCandidate.title.like("Shutter Island%")
                )
            )
            label = await db.scalar(
                select(CollectionItem.release_label).where(CollectionItem.id == wrong)
            )
            return waiting & {wrong, right}, int(results or 0), label

    assert await state() == ({wrong}, 0, None)
    assert await _of(rows, step) == []

    # A snapshot stands in for the backup, so it must be able to bring the lookup back, and the
    # search results that point at it.
    await go(rows, service.put_back(service.Snapshot.read(file)), words="Put them back")
    assert await state() == (set(), 1, "Paramount Pictures")
    async with AsyncSession(rows.engine) as db:
        assert [page.item.id for page in await pages_of_another_format(db)] == [wrong]


@pytest_asyncio.fixture
async def directed(rows: World, monkeypatch: pytest.MonkeyPatch) -> FakePersonClient:
    """Three owned films by one director, whose stored set is short of the first; TMDB's list
    of shorts names it still."""
    discs = [await _copy(rows, f"Film {n}", "blu_ray") for n in range(3)]
    async with AsyncSession(rows.engine) as db:
        films = list(
            await db.scalars(
                select(Movie)
                .join(CollectionItem, CollectionItem.movie_id == Movie.id)
                .where(CollectionItem.id.in_(discs))
                .order_by(Movie.title)
            )
        )
        for film in films:
            db.add(
                MovieCredit(
                    id=uuid.uuid4(),
                    movie_id=film.id,
                    person_name=PERSON[1],
                    tmdb_person_id=PERSON[0],
                    role="director",
                )
            )
        ids = [film.tmdb_id or 0 for film in films]
        db.add(
            CompletionSet(
                id=uuid.uuid4(),
                set_type="director",
                set_key=str(PERSON[0]),
                set_name=PERSON[1],
                member_tmdb_ids=ids[1:],
                set_metadata={"members": []},
                last_refreshed=datetime(2026, 12, 24),
            )
        )
        await db.commit()
    credits = PersonMovieCredits(
        id=PERSON[0], crew=[_credit(i, f"Film {i}", job="Director") for i in ids]
    )
    fake = FakePersonClient({PERSON[0]: credits}, on_unknown="empty")
    fake.shorts[PERSON[0]] = {ids[0]}

    class Client:
        async def __aenter__(self) -> FakePersonClient:
            return fake

        async def __aexit__(self, *args: object) -> None:
            return None

    monkeypatch.setattr(as8_refresh_sets, "TMDBClient", Client)
    return fake


async def test_the_refresh_step_rebuilds_the_sets_and_mends_the_one_short_of_a_film(
    rows: World, directed: FakePersonClient
) -> None:
    async with AsyncSession(rows.engine) as db:
        assert [film.title for film in await owned_but_missing(db)] == [f"{MARK}Film 0"]
    step = as8_refresh_sets.STEP
    [row] = await _of(rows, step)
    assert (row.table, row.label) == ("completion_sets", PERSON[1])
    assert row.after is not None and len(row.after["member_tmdb_ids"]) == 3
    assert row.after["last_refreshed"] == service.AT_APPLY

    await go(rows, step)

    async with AsyncSession(rows.engine) as db:
        assert await owned_but_missing(db) == []
        stored = await db.scalar(
            select(CompletionSet).where(CompletionSet.set_key == str(PERSON[0]))
        )
        assert stored is not None and stored.set_metadata is not None
        assert len(stored.member_tmdb_ids) == 3 and stored.set_metadata["dropped"] == []


async def test_the_refresh_step_refuses_when_tmdb_fails_or_answers_differently(
    rows: World, directed: FakePersonClient
) -> None:
    """Between the dry run and the write TMDB dropped a film: another plan, so no write."""
    step = as8_refresh_sets.STEP
    found = await plan(rows.engine, step)
    kept = directed._filmographies[PERSON[0]]
    directed._filmographies[PERSON[0]] = PersonMovieCredits(id=PERSON[0], crew=kept.crew[:2])
    with pytest.raises(Refused, match="hash"):
        await go(rows, step, expect_hash=found.hash)

    directed.shorts_fail.add(PERSON[0])
    with pytest.raises(Refused, match="could not be read from TMDB"):
        await plan(rows.engine, step)
    async with AsyncSession(rows.engine) as db:
        assert len(await owned_but_missing(db)) == 1
