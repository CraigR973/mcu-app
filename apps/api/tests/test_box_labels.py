"""AS8 (decision 6 of `DECISIONS.md` #452): discs that disagree inside one box show no label.

A page's label is one release's. Four discs of one Daniel Craig box carried two studios' names,
and a label on a box is right only when every disc's page agrees on it.
"""

from __future__ import annotations

from datetime import datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.collection_item import CollectionItem
from src.services.specs.backfill import trashed_specs
from src.services.specs.box_labels import boxes_that_disagree
from src.services.specs.runner import apply_specs
from tests.test_spec_backfill import (
    FIGHT_CLUB_ONE_UK,
    FIGHT_CLUB_PAGE,
    FIGHT_CLUB_UK,
    FakeBlurayCom,
    FakeBrave,
    _disc,
    _film,
    _lookup,
    _run,
    _trashed_with_specs,
)
from tests.test_spec_backfill import db as db
from tests.unique_ids import unique_id

NOW = datetime(2026, 12, 28)
BOX = "The James Bond Collection Box Set"
#: The captured page's own label, which `apply_specs` reads off it.
PAGE_LABEL = "20th Century Fox"


async def _in(
    db: AsyncSession, box: str | None, label: str | None, *, paged: bool = True
) -> CollectionItem:
    number = unique_id()
    film = await _film(db, f"Film {number}", year=1999, tmdb_id=number)
    return await _disc(
        db,
        film,
        "blu_ray",
        sub_category=box,
        release_label=label,
        specs_source_url=f"https://www.blu-ray.com/movies/F-Blu-ray/{number}/" if paged else None,
    )


async def _read_page(db: AsyncSession, disc: CollectionItem) -> str | None:
    """Store the captured page on the disc, as a batch does, and return its label."""
    assert await apply_specs(db, disc, FIGHT_CLUB_PAGE, url=FIGHT_CLUB_UK, now=NOW)
    await db.refresh(disc)
    return disc.release_label


async def _labels(db: AsyncSession, *discs: CollectionItem) -> list[str | None]:
    for disc in discs:
        await db.refresh(disc)
    return [disc.release_label for disc in discs]


async def test_the_captured_page_has_the_label_these_tests_expect(db: AsyncSession) -> None:
    assert await _read_page(db, await _in(db, None, None, paged=False)) == PAGE_LABEL


async def test_a_label_that_agrees_with_its_box_stays(db: AsyncSession) -> None:
    others = [await _in(db, BOX, PAGE_LABEL) for _ in range(2)]
    unread = await _in(db, BOX, None, paged=False)
    assert await _read_page(db, await _in(db, BOX, None, paged=False)) == PAGE_LABEL
    assert await _labels(db, *others, unread) == [PAGE_LABEL, PAGE_LABEL, None]


async def test_the_first_label_in_a_box_stays(db: AsyncSession) -> None:
    await _in(db, BOX, None, paged=False)
    assert await _read_page(db, await _in(db, BOX, None, paged=False)) == PAGE_LABEL


async def test_a_label_that_disagrees_clears_the_whole_box(db: AsyncSession) -> None:
    others = [await _in(db, BOX, "Warner Bros.") for _ in range(2)]
    elsewhere = await _in(db, "Hammer Box Set", "Studio Canal")
    single = await _in(db, None, "Arrow")
    disc = await _in(db, BOX, None, paged=False)
    assert await _read_page(db, disc) is None
    assert disc.region_code is not None or disc.video_specs is not None, "only the label goes"
    assert await _labels(db, *others) == [None, None]
    assert await _labels(db, elsewhere, single) == ["Studio Canal", "Arrow"]


async def test_a_box_already_cleared_stays_cleared(db: AsyncSession) -> None:
    others = [await _in(db, BOX, None) for _ in range(3)]
    disc = await _in(db, BOX, None, paged=False)
    assert await _read_page(db, disc) is None
    assert await _labels(db, *others) == [None, None, None]


@pytest.mark.parametrize("grouping", ["Thriller", None])
async def test_discs_that_share_no_box_keep_their_own_labels(
    db: AsyncSession, grouping: str | None
) -> None:
    """A sub-category ("Thriller") is a shelf, not a box."""
    other = await _in(db, grouping, "Warner Bros.")
    assert await _read_page(db, await _in(db, grouping, None, paged=False)) == PAGE_LABEL
    assert await _labels(db, other) == ["Warner Bros."]


async def test_a_disc_in_the_bin_has_no_say(db: AsyncSession) -> None:
    binned = await _in(db, BOX, "Warner Bros.")
    binned.deleted_at = NOW
    await db.flush()
    assert await _read_page(db, await _in(db, BOX, None, paged=False)) == PAGE_LABEL
    assert await _labels(db, binned) == ["Warner Bros."]


async def test_a_label_copied_back_from_a_binned_copy_follows_the_rule_too(
    db: AsyncSession,
) -> None:
    film = await _film(db, "Fight Club", year=1999, tmdb_id=990_000_550)
    await _trashed_with_specs(db, film, FIGHT_CLUB_UK, "B")
    [held] = (await trashed_specs(db)).values()
    held.release_label = PAGE_LABEL
    disc = await _disc(db, film, "blu_ray", sub_category=BOX)
    other = await _in(db, BOX, "Warner Bros.")
    await db.commit()
    await _run(db, FakeBrave({"Fight Club": FIGHT_CLUB_ONE_UK}), FakeBlurayCom({}))
    assert (await _lookup(db, disc)).how == "restored"
    assert await _labels(db, disc, other) == [None, None]


async def test_only_boxes_whose_labels_disagree_are_found(db: AsyncSession) -> None:
    bond = [await _in(db, BOX, label) for label in ("Fox", "Fox", "Warner Bros.")]
    await _in(db, BOX, None)
    for label in ("Arrow", "Arrow"):
        await _in(db, "Hammer Box Set", label)
    for label in ("Arrow", "Eureka"):
        await _in(db, "Thriller", label)
        await _in(db, None, label)
    found = await boxes_that_disagree(db)
    assert {box: {disc.id for disc in discs} for box, discs in found.items()} == {
        BOX: {disc.id for disc in bond}
    }
