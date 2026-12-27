"""The Disc specs queue settled by rule — `DECISIONS.md` #437.

Each rule is shown on the shape of the live disc it was found on (22 Dec), and each guard on the
live disc it keeps waiting. The script's tests prove it writes only the approved counts, only
for discs still as the plan read them, and each page as the matcher's own pick.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from datetime import date
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.models.admin_action import AdminAction
from src.models.collection_item import CollectionItem
from src.models.movie import Movie
from src.models.profile import Profile, UserRole
from src.models.specs_backfill import SpecCandidate, SpecLookup
from src.scripts import settle_spec_queue as script
from src.services.found_for import stamp
from src.services.specs.candidates import Disc, judge
from src.services.specs.queue_rules import settle
from src.services.specs.search import SearchHit

SEVERAL = "3 UK editions match. Pick the one on the shelf."
LATER_FILM = (
    "The page is for a 2014 film and this one is from 1936, so its specs were not used. "
    "Pick the right page."
)
CATALOGUED = date(2026, 9, 20)


def page(number: int, title: str, released: str | None = None) -> SearchHit:
    slug = title.split(" (")[0].replace(" ", "-")
    when = f" Release Date {released}." if released else ""
    return SearchHit(
        url=f"https://www.blu-ray.com/movies/{slug}/{number}/",
        title=title,
        description=f"{title.split(' (')[0]}{when} Blu-ray reviews, news, specs.",
    )


def disc(title: str, year: int | None, fmt: str = "blu_ray") -> Disc:
    return Disc(title=title, year=year, format_code=fmt, catalogued_on=CATALOGUED)


def decide(hits: list[SearchHit], film: Disc, *, note: str = SEVERAL, edition: str | None = None):
    return settle(judge(hits, film), film, note=note, typed_edition=edition)


BATMAN = [
    page(1, "The Batman 4K Blu-ray (4K Ultra HD + Blu-ray) (United Kingdom)", "June 13, 2022"),
    page(2, "Batman 4K Blu-ray (4K Ultra HD + Blu-ray) (United Kingdom)", "June 3, 2019"),
    page(3, "The Batman 4K Blu-ray (HMV Exclusive SteelBook) (United Kingdom)", "June 13, 2022"),
    page(4, "Batman 4K Blu-ray (SteelBook) (United Kingdom)", "July 4, 2022"),
    page(5, "Batman 4K Blu-ray (Zavvi Exclusive SteelBook) (United Kingdom)", "September 16, 2019"),
]

FURY = [
    page(
        10, "Fury Blu-ray (Mastered in 4K / Expanded Colour) (United Kingdom)", "February 23, 2015"
    ),
    page(11, "Fury Blu-ray (United Kingdom)", "July 1, 2019"),
    page(12, "Fury Blu-ray (Sainsbury's Exclusive) (United Kingdom)", "February 23, 2015"),
    page(13, "The Fury Blu-ray (United Kingdom)", "October 28, 2013"),
    page(14, "Fury Blu-ray (HMV Exclusive SteelBook) (United Kingdom)", "February 23, 2015"),
]

DR_NO = [
    page(20, "Dr. No Blu-ray (James Bond) (United Kingdom)", "October 20, 2008"),
    page(21, "Dr. No Blu-ray (SteelBook) (United Kingdom)", "October 3, 2022"),
]


def test_s1_a_page_another_film_shares_but_for_the_article_drops_out() -> None:
    found = decide(BATMAN, disc("Batman", 1989, "4k_uhd"))
    assert found is not None and found.rule == "exact title"
    assert found.url == BATMAN[1].url


def test_s1_works_the_other_way_round_for_the_later_film() -> None:
    found = decide(BATMAN, disc("The Batman", 2022, "4k_uhd"))
    assert found is not None and found.url == BATMAN[0].url


def test_s1_refuses_a_pick_that_is_not_the_titles_first_release() -> None:
    """Fury (1936): four 2015 pages of the 2014 film come before the plain 2019 one."""
    assert decide(FURY, disc("Fury", 1936)) is None


def test_s1_reads_accents_and_an_ampersand_as_every_other_site_does() -> None:
    """AS8 (CR56-02): the queue's own key deleted "é" and "&", so "Amélie" was "amlie" and
    matched no page spelt "Amelie"."""
    pages = [
        page(60, "Amelie Blu-ray (United Kingdom)", "October 10, 2011"),
        page(61, "The Amelie Blu-ray (United Kingdom)", "October 10, 2018"),
    ]
    found = decide(pages, disc("Amélie", 2001))
    assert found is not None and found.rule == "exact title"
    assert found.url == pages[0].url


def test_s2_one_release_listed_twice_takes_the_dated_page() -> None:
    hits = [
        page(
            30,
            "King Arthur: Legend of the Sword 4K Blu-ray (4K Ultra HD + Blu-ray) (United Kingdom)",
        ),
        page(
            31,
            "King Arthur: Legend of the Sword 4K Blu-ray (4K Ultra HD + Blu-ray) (United Kingdom)",
            "September 25, 2017",
        ),
    ]
    found = decide(hits, disc("King Arthur: Legend of the Sword", 2017, "4k_uhd"))
    assert found is not None and found.rule == "listed twice"
    assert found.url == hits[1].url


def test_s2_two_pages_of_one_title_months_apart_are_two_films() -> None:
    hits = [
        page(40, "Titanic Blu-ray (United Kingdom)", "September 10, 2012"),
        page(41, "Titanic Blu-ray (United Kingdom)", "April 2, 2012"),
    ]
    assert decide(hits, disc("Titanic", 2012)) is None


def test_s3_a_bracket_naming_no_edition_counts_as_plain() -> None:
    found = decide(DR_NO, disc("Dr. No", 1962))
    assert found is not None and found.rule == "alternative title"
    assert found.url == DR_NO[0].url


def test_s3_mastered_in_4k_is_an_edition() -> None:
    hits = [
        page(
            50,
            "Taxi Driver Blu-ray (40th Anniversary Edition) (United Kingdom)",
            "November 7, 2016",
        ),
        page(51, "Taxi Driver Blu-ray (Mastered in 4K) (United Kingdom)", "September 2, 2013"),
        page(
            52, "Taxi Driver Blu-ray (Zavvi Exclusive SteelBook) (United Kingdom)", "July 28, 2013"
        ),
    ]
    assert decide(hits, disc("Taxi Driver", 1976)) is None


def test_s5_a_copy_typed_as_an_import_is_skipped_whatever_it_waits_for() -> None:
    found = decide(DR_NO, disc("Rosemary's Baby", 1968), note=LATER_FILM, edition="French Import")
    assert found is not None and found.rule == "import" and found.url is None


def test_no_rule_answers_a_disc_whose_page_was_another_years_film() -> None:
    """The rejected page could be chosen again, so only several-editions discs are answered."""
    assert decide(DR_NO, disc("Dr. No", 1962), note=LATER_FILM) is None


def test_a_film_with_no_year_is_never_settled() -> None:
    assert decide(DR_NO, disc("Dr. No", None)) is None


def test_a_page_released_after_the_copy_was_catalogued_drops_out() -> None:
    """Without the cut-off, S3 would take the "(James Bond)" page."""
    hits = [
        page(60, "Dr. No Blu-ray (James Bond) (United Kingdom)", "October 20, 2026"),
        page(61, "Dr. No Blu-ray (SteelBook) (United Kingdom)", "October 3, 2022"),
        page(62, "Dr. No Blu-ray (Zavvi Exclusive SteelBook) (United Kingdom)", "May 4, 2015"),
    ]
    assert decide(hits, disc("Dr. No", 1962)) is None
    early = Disc(title="Dr. No", year=1962, format_code="blu_ray", catalogued_on=date(2026, 12, 1))
    found = decide(hits, early)
    assert found is not None and found.url == hits[0].url


# ---------------------------------------------------------------------------
# The script
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def db(db_conn: AsyncConnection) -> AsyncIterator[AsyncSession]:
    session = AsyncSession(
        bind=db_conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )
    try:
        yield session
    finally:
        await session.close()


async def _owner(db: AsyncSession) -> Profile:
    owner = Profile(
        id=uuid.uuid4(),
        display_name=f"Owner {uuid.uuid4().hex[:6]}",
        role=UserRole.admin,
        pin_hash="test-pin-hash",
    )
    db.add(owner)
    await db.flush()
    return owner


async def _waiting(
    db: AsyncSession,
    title: str,
    year: int,
    hits: list[SearchHit],
    *,
    fmt: str = "blu_ray",
    note: str = SEVERAL,
    **copy: Any,
) -> SpecLookup:
    film = Movie(
        id=uuid.uuid4(),
        tmdb_id=900_000 + abs(hash(title)) % 99_999,
        title=title,
        original_title=title,
        year=year,
        media_type="film",
    )
    db.add(film)
    await db.flush()
    item = CollectionItem(
        id=uuid.uuid4(), movie_id=film.id, formats=[fmt], import_source_row=7, **copy
    )
    db.add(item)
    await db.flush()
    lookup = SpecLookup(
        id=uuid.uuid4(),
        collection_item_id=item.id,
        found_for=stamp(film),
        status="needs_you",
        note=note,
        attempts=0,
    )
    db.add(lookup)
    await db.flush()
    for rank, hit in enumerate(hits):
        db.add(
            SpecCandidate(
                id=uuid.uuid4(),
                lookup_id=lookup.id,
                url=hit.url,
                title=hit.title,
                snippet=hit.description,
                rank=rank,
                matches=True,
            )
        )
    await db.commit()
    return lookup


async def _three(db: AsyncSession) -> tuple[SpecLookup, SpecLookup, SpecLookup]:
    dr_no = await _waiting(db, "Dr. No", 1962, DR_NO)
    rosemary = await _waiting(
        db, "Rosemary's Baby", 1968, DR_NO, note=LATER_FILM, edition="French Import"
    )
    fury = await _waiting(db, "Fury", 1936, FURY)
    return dr_no, rosemary, fury


async def test_the_plan_writes_nothing_and_apply_writes_it_as_the_matchers_pick(
    db: AsyncSession,
) -> None:
    dr_no, rosemary, fury = await _three(db)
    plan = await script.plan_settling(db)
    saved = plan.saved()
    assert plan.waiting == 3
    assert script.counts(saved["settle"]) == {"pages": 1, "skips": 1}
    for lookup in (dr_no, rosemary, fury):
        await db.refresh(lookup)
        assert lookup.status == "needs_you"

    owner = await _owner(db)
    result = await script.apply_plan(
        db, saved, script.plan_hash(saved), owner, approved={"pages": 1, "skips": 1}
    )
    assert (result.pages, result.skips) == (1, 1)

    await db.refresh(dr_no)
    assert dr_no.status == "accepted" and dr_no.how == "auto"
    assert dr_no.accepted_url == DR_NO[0].url and dr_no.decided_by is None
    await db.refresh(rosemary)
    assert rosemary.status == "skipped"
    assert (
        await db.scalar(
            select(func.count())
            .select_from(SpecCandidate)
            .where(SpecCandidate.lookup_id == rosemary.id)
        )
        == 0
    )
    await db.refresh(fury)
    assert fury.status == "needs_you"

    item = await db.get(CollectionItem, dr_no.collection_item_id)
    assert item is not None and item.edition is None and item.specs_source_url is None
    audits = list(
        await db.scalars(select(AdminAction).where(AdminAction.target_table == "spec_lookups"))
    )
    assert {a.target_id for a in audits} == {str(dr_no.id), str(rosemary.id)}
    assert all(a.action_type == "update" and a.user_id == owner.id for a in audits)
    assert all(a.changes["atWordOf"] == script.WORD for a in audits)


@pytest.mark.parametrize(
    "approved", [{"pages": 2, "skips": 1}, {"pages": 1, "skips": 0}, script.APPROVED]
)
async def test_any_other_count_writes_nothing(db: AsyncSession, approved: dict[str, int]) -> None:
    dr_no, _, _ = await _three(db)
    saved = (await script.plan_settling(db)).saved()
    with pytest.raises(SystemExit, match="Nothing was written"):
        await script.apply_plan(db, saved, script.plan_hash(saved), await _owner(db), approved)
    await db.refresh(dr_no)
    assert dr_no.status == "needs_you"


async def test_another_plan_than_the_hashed_one_writes_nothing(db: AsyncSession) -> None:
    dr_no, _, _ = await _three(db)
    saved = (await script.plan_settling(db)).saved()
    with pytest.raises(SystemExit, match="not the one whose hash"):
        await script.apply_plan(
            db, saved, "0" * 64, await _owner(db), approved={"pages": 1, "skips": 1}
        )
    await db.refresh(dr_no)
    assert dr_no.status == "needs_you"


async def test_a_disc_somebody_decided_after_the_plan_stops_everything(db: AsyncSession) -> None:
    dr_no, rosemary, _ = await _three(db)
    saved = (await script.plan_settling(db)).saved()
    owner = await _owner(db)
    rosemary.decided_by = owner.id
    await db.commit()
    with pytest.raises(SystemExit, match="not as the plan read it"):
        await script.apply_plan(
            db, saved, script.plan_hash(saved), owner, approved={"pages": 1, "skips": 1}
        )
    await db.rollback()
    await db.refresh(dr_no)
    assert dr_no.status == "needs_you"


async def test_a_disc_a_person_has_decided_is_not_planned(db: AsyncSession) -> None:
    dr_no = await _waiting(db, "Dr. No", 1962, DR_NO)
    dr_no.decided_by = (await _owner(db)).id
    await db.commit()
    plan = await script.plan_settling(db)
    assert plan.waiting == 0 and plan.settle == []


async def test_a_page_matched_under_the_uk_title_still_counts(db: AsyncSession) -> None:
    """X2 was searched as "X-Men 2"; its stored pages match though the film's title is X2."""
    hits = [
        page(70, "X-Men 2 Blu-ray (X2: X-Men United) (United Kingdom)", "November 24, 2008"),
        page(71, "X-Men 2 Blu-ray (SteelBook) (United Kingdom)", "May 2, 2016"),
    ]
    await _waiting(db, "X2", 2003, hits)
    saved = (await script.plan_settling(db)).saved()
    assert [item["url"] for item in saved["settle"]] == [hits[0].url]
