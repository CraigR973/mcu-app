"""AS9's live write: the review films that #452's choice 7 settles, and the ones it leaves.

The rules first, on what TMDB said of the twelve listings waiting on 27 Dec; then the shipped
step, planned and applied through the wrapper on rows really committed to the test database.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from datetime import date, datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.live_steps import as9_review_films
from src.live_steps.as9_review_films import settles
from src.models.admin_action import AdminAction
from src.models.cinema import CinemaFilm, CinemaScreening
from src.services.cinemas.identity import read_title
from src.services.cinemas.metadata import Candidate, Metadata, ReleaseEvent
from src.services.cinemas.venues import BY_SLUG
from src.services.live_write import plan
from tests.test_live_write import World, go
from tests.test_live_write import world as world


def tmdb(tmdb_id: int, title: str, released: str | None, *uk: str, votes: int = 0) -> Candidate:
    return Candidate(
        tmdb_id=tmdb_id,
        title=title,
        original_title=title,
        primary_release_date=date.fromisoformat(released) if released else None,
        gb_theatrical=[ReleaseEvent(date=date.fromisoformat(d), type=3) for d in uk],
        vote_count=votes,
    )


KING = [
    tmdb(504949, "The King", "2019-10-11", votes=3767),
    tmdb(1145110, "King", "2026-12-24", "2026-12-24"),
]
CAT = [
    tmdb(10588, "The Cat in the Hat", "2003-11-21", "2004-04-02", votes=1966),
    tmdb(1117898, "The Cat in the Hat", "2026-10-31", "2026-12-04", votes=68),
    tmdb(43580, "The Cat in the Hat", "1971-03-10", votes=58),
]
FROZEN = [
    tmdb(44363, "Frozen", "2010-02-05", "2010-02-05", votes=2136),
    tmdb(109445, "Frozen", "2013-11-20", "2013-12-06", votes=18220),
    tmdb(26041, "Frozen", "2005-03-12", "2005-05-07", votes=20),
]
NINE = [
    tmdb(19494, "Nine to Five", "1980-12-18", "1981-02-05", votes=645),
    tmdb(1280053, "9 to 5", None),
    tmdb(292961, "Nine to Five", "2009-01-30"),
]
ONLY, OPENING, STRAND = (
    "the only film of its title",
    "the only one opening in UK cinemas then",
    "a cinema's strand, and by far the best known of its title",
)


@pytest.mark.parametrize(
    ("listed", "candidates", "unread", "opens", "answer"),
    [
        ("King", KING, 0, "2026-12-24", (1145110, OPENING)),
        ("King (Hindi)", KING, 0, "2026-12-24", (1145110, OPENING)),
        ("The Cat in the Hat", CAT, 0, "2026-11-29", (1117898, OPENING)),
        ("The Cat in the Hat", CAT, 0, "2026-12-04", (1117898, OPENING)),
        (
            "The Snowman and the Snowdog",
            [tmdb(185025, "The Snowman and the Snowdog", "2012-12-24", "2012-12-24", votes=90)],
            0,
            "2026-11-27",
            (185025, ONLY),
        ),
        (
            "Gone to Earth",
            [tmdb(79401, "Gone to Earth", "1950-11-06", "1950-11-06", votes=40)],
            0,
            "2026-12-28",
            (79401, ONLY),
        ),
        (
            "The Incomer",
            [tmdb(1554956, "The Incomer", "2026-09-04", "2026-09-04", votes=50)],
            0,
            "2026-12-28",
            (1554956, ONLY),
        ),
        (
            "Days and Nights in the Forest",
            [tmdb(35867, "Days and Nights in the Forest", "1970-01-16", votes=42)],
            0,
            "2026-12-28",
            (35867, ONLY),
        ),
        ("Toddler Club: Frozen", FROZEN, 4, "2027-01-01", (109445, STRAND)),
        ("Nine to Five - 4K", NINE, 0, "2026-12-29", None),
    ],
)
def test_the_twelve_of_27_dec(
    listed: str, candidates: list[Candidate], unread: int, opens: str, answer: object
) -> None:
    shown = date.fromisoformat(opens)
    assert settles(read_title(listed, shown), candidates, unread, shown) == answer


def _of(
    listed: str, candidates: list[Candidate], unread: int = 0, opens: str = "2027-01-01"
) -> int | None:
    shown = date.fromisoformat(opens)
    found = settles(read_title(listed, shown), candidates, unread, shown)
    return found[0] if found else None


def test_one_film_with_another_of_its_title_unread_is_not_the_only_one() -> None:
    assert _of("The Incomer", [tmdb(1, "The Incomer", "2001-01-01")], unread=1) is None
    assert _of("The Incomer", [tmdb(1, "Another Film", "2001-01-01")]) is None


def test_a_film_opens_within_thirty_days_and_alone() -> None:
    old = tmdb(1, "Solo", "1990-01-01", "1990-01-01")
    new = tmdb(2, "Solo", "2027-01-31", "2027-01-31")
    assert _of("Solo", [old, new], opens="2027-01-01") == 2
    assert _of("Solo", [old, new], opens="2027-03-02") == 2
    assert _of("Solo", [old, new], opens="2026-12-31") is None
    assert _of("Solo", [old, new], opens="2027-03-03") is None
    assert _of("Solo", [new, tmdb(3, "Solo", "2027-01-15", "2027-01-15")]) is None
    # A cinema that calls it a reissue is not opening it, and a UK re-release is not a first.
    assert _of("Solo (4K Restoration)", [old, new]) is None
    again = tmdb(4, "Solo", "1990-01-01", "1990-01-01", "2027-01-01")
    assert _of("Solo", [again, tmdb(5, "Solo", "1970-01-01")]) is None


def test_a_strands_film_needs_five_times_the_next_ones_votes() -> None:
    small = tmdb(1, "Solo", "1990-01-01", votes=100)
    assert _of("Toddler Club: Solo", [small, tmdb(2, "Solo", "2000-01-01", votes=500)]) == 2
    assert _of("Toddler Club: Solo", [small, tmdb(2, "Solo", "2000-01-01", votes=499)]) is None
    # A film the lookup named and did not read counts as the next one.
    known = [small, tmdb(2, "Solo", "2000-01-01", votes=500)]
    assert _of("Toddler Club: Solo", known, unread=101) is None
    # Only a strand: a plain title, a format and a preview say nothing of which film it is.
    for listed in ("Solo", "(IMAX) Solo", "Members' Preview: Solo"):
        assert _of(listed, known) is None


# ---------------------------------------------------------------------------
# The step, through the wrapper
# ---------------------------------------------------------------------------

MARK = "as9-step:"


@pytest_asyncio.fixture
async def listed(world: World) -> AsyncIterator[dict[str, uuid.UUID]]:
    """Six listings: three a rule settles (one question asked by two cinemas), one no rule
    does, one with nothing to come, and one already settled."""
    now = utcnow()
    today = now.date()
    soon = [
        tmdb(504949, "The Kingly", "2019-10-11", votes=3767),
        tmdb(1145110, "Kingly", today.isoformat(), today.isoformat()),
    ]
    lone = [tmdb(185025, "Snowdogly", "2012-12-24", "2012-12-24")]
    films = {
        "king-odeon": ("odeon-braehead", "Kingly", soon, 2, "review"),
        "king-vue": ("vue-st-enoch", "Kingly (Hindi)", soon, 3, "review"),
        "snowdog": ("gft", "Snowdogly", lone, 1, "review"),
        "nine": ("gft", "Nine to Five - 4K", NINE, 1, "review"),
        "ended": ("gft", "Endedly", [tmdb(7, "Endedly", "1950-01-01")], -1, "review"),
        "settled": ("gft", "Settledly", [tmdb(8, "Settledly", "1950-01-01")], 1, "verified"),
    }
    ids: dict[str, uuid.UUID] = {}
    async with AsyncSession(world.engine) as db:
        for key, (slug, title, candidates, days, status) in films.items():
            venue = BY_SLUG[slug]
            record = Metadata(
                source=venue.source,
                film_key=MARK + key,
                fingerprint="0" * 64,
                fetched_utc=now,
                state="ambiguous" if len(candidates) > 1 else "candidate",
                rule="ac3",
                candidates=candidates,
            )
            film = CinemaFilm(
                id=uuid.uuid4(),
                source=venue.source,
                source_key=MARK + key,
                title=title,
                identity_status=status,
                evidence={"metadata": record.model_dump(mode="json")},
                last_seen_utc=now,
            )
            db.add(film)
            await db.flush()
            ids[key] = film.id
            starts = now + timedelta(days=days)
            db.add(
                CinemaScreening(
                    film_id=film.id,
                    venue_id=venue.id,
                    source_key=MARK + key,
                    identity_strength="source",
                    local_date=starts.date(),
                    source_local_start=starts.isoformat(),
                    starts_utc=starts,
                    first_seen_utc=now - timedelta(days=30),
                    last_seen_utc=now,
                )
            )
        await db.commit()
    try:
        yield ids
    finally:
        async with AsyncSession(world.engine) as db:
            await db.execute(
                delete(CinemaScreening).where(CinemaScreening.source_key.like(f"{MARK}%"))
            )
            await db.execute(delete(CinemaFilm).where(CinemaFilm.source_key.like(f"{MARK}%")))
            await db.execute(delete(AdminAction).where(AdminAction.target_table == "cinema_films"))
            await db.commit()


async def test_the_step_settles_what_a_rule_does_and_leaves_the_rest(
    world: World, listed: dict[str, uuid.UUID]
) -> None:
    step = as9_review_films.STEP
    planned = [row for row in (await plan(world.engine, step)).rows if row.table == "cinema_films"]
    settled = {listed[key] for key in ("king-odeon", "king-vue", "snowdog")}
    assert {row.key[0] for row in planned} == settled
    assert {row.table for row in (await plan(world.engine, step)).rows} == {
        "cinema_films",
        "cinema_screenings",
    }

    await go(world, step)

    async with AsyncSession(world.engine) as db:
        films = {film.id: film for film in await db.scalars(select(CinemaFilm))}
        said = list(
            await db.scalars(select(AdminAction).where(AdminAction.target_table == "cinema_films"))
        )
        times = {
            row.film_id: row.release_category
            for row in await db.scalars(
                select(CinemaScreening).where(CinemaScreening.source_key.like(f"{MARK}%"))
            )
        }
    status = {key: films[film].identity_status for key, film in listed.items()}
    assert status == {
        "king-odeon": "verified",
        "king-vue": "verified",
        "snowdog": "verified",
        "nine": "review",
        "ended": "review",
        "settled": "verified",
    }
    assert films[listed["king-vue"]].evidence["tmdbId"] == 1145110
    assert films[listed["snowdog"]].evidence["tmdbId"] == 185025
    # As a tap leaves it: the decision, who made it and when, and one audit row a question.
    reviewed = films[listed["king-odeon"]].evidence["reviewed"]
    assert reviewed["tmdbId"] == 1145110
    assert datetime.fromisoformat(reviewed["atUtc"]) > utcnow() - timedelta(minutes=5)
    assert {str(row.user_id) for row in said} == {reviewed["byProfileId"]}
    assert sorted(row.changes["decision"]["tmdbId"] for row in said) == [185025, 1145110]
    assert times[listed["king-vue"]] == "newRelease"
    assert times[listed["snowdog"]] == "olderFilm"
    assert times[listed["nine"]] == "unclassified"
    assert list((await plan(world.engine, step)).rows) == []


def test_the_rules_are_not_part_of_the_morning_job() -> None:
    """They were approved for one list at one count; a standing rule is another decision."""
    from pathlib import Path

    src = Path(as9_review_films.__file__).parents[1]
    users = [
        path.name
        for path in src.rglob("*.py")
        if path.name != "as9_review_films.py" and "as9_review_films" in path.read_text()
    ]
    assert users == []
