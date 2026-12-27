"""AS9 (CT60-02): a listing TMDB has no film for joins the one film another cinema shows.

The rule first, on facts alone, from the real listings of late December; then the stored
programme, written the way the refresh writes it.
"""

import uuid
from collections.abc import Iterable
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.clock import utcnow
from src.models.admin_action import AdminAction
from src.models.cinema import (
    CinemaCoverage,
    CinemaFilm,
    CinemaRefreshRun,
    CinemaScreening,
    CinemaVenue,
)
from src.models.health import JobHeartbeat
from src.models.movie import Movie
from src.models.profile import Profile, UserRole
from src.services.cinemas import films as film_reads
from src.services.cinemas import refresh, store
from src.services.cinemas.domain import LONDON, Showing, Snapshot, local_start
from src.services.cinemas.identity import NO_FILM, Facts, read_title
from src.services.cinemas.join import Answer, Listed, Shown, join_listings, the_film
from src.services.cinemas.metadata import Candidate, Metadata, ReleaseEvent, fingerprint
from src.services.cinemas.venues import BY_SLUG, VENUES, Venue
from tests.test_collection_write_api import admin as admin
from tests.test_collection_write_api import api_session as api_session

HERE, THERE, ELSEWHERE = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
JAN = (date(2027, 1, 2), date(2027, 1, 7))


def film(tmdb_id: int, title: str, *uk: str, original: str | None = None, **facts: Any):
    return Candidate(
        tmdb_id=tmdb_id,
        title=title,
        original_title=original or title,
        primary_release_date=date.fromisoformat(uk[0]) if uk else None,
        gb_theatrical=[ReleaseEvent(date=date.fromisoformat(d), type=3) for d in uk],
        **facts,
    )


ZERO = film(
    1408207,
    "Zero A.D.: The Birth of Christ",
    "2027-01-01",
    directors=["Alejandro Monteverde"],
    runtime=115,
)
DUNE = film(1170608, "Dune: Part Three", "2026-12-18", runtime=150)
HEXED = film(1538497, "Hexed", "2026-11-27", runtime=103)


def shown(record: Candidate, days=(date(2026, 12, 28), date(2027, 1, 2)), at=THERE, source="ct"):
    return Shown(record, {source}, {at: days})


def answer(
    title: str,
    films: Iterable[Shown],
    days=JAN,
    source: str = "cineworld",
    **facts: Any,
) -> Answer:
    listing = Listed(read_title(title, days[0]), Facts(**facts), source, days)
    return the_film(listing, list(films), {HERE})


# ---------------------------------------------------------------------------
# The rule
# ---------------------------------------------------------------------------


def test_zero_ad_joins_the_film_called_that_before_its_colon():
    assert answer("ZERO A.D.", [shown(ZERO), shown(DUNE)]).film == ZERO


def test_a_listing_of_the_films_own_title_joins_it():
    assert answer("Disney's Hexed", [shown(HEXED)]).film == HEXED
    assert answer("Dune: Part Three - The IMAX Experience", [shown(DUNE)]).film == DUNE
    foreign = film(1, "Pan's Labyrinth", "2006-11-24", original="El Laberinto del Fauno")
    assert answer("El laberinto del fauno", [shown(foreign)]).film == foreign


def test_a_rerun_of_dune_never_joins_part_three_and_the_other_way_round():
    """The dangerous half: the older film's title is the new one's before its colon."""
    said = answer("Dune", [shown(DUNE)])
    assert said.film is None and said.matches == (1170608,)
    assert said.against is not None and "a number" in said.against
    dune = film(438631, "Dune", "2021-10-21")
    # The listing's own title is never cut at its colon.
    assert answer("Dune: Part Three", [shown(dune)]) == Answer()
    assert answer("Zero A.D.: The Birth of Christ", [shown(film(9, "Zero A.D."))]) == Answer()


@pytest.mark.parametrize(
    "after", ["Part Three", "Part 3", "Chapter 4", "Part II", "Volume 2", "2", "Episode IV", "3D"]
)
def test_what_follows_the_colon_is_not_a_number(after):
    numbered = film(5, f"Saga: {after}", "2027-01-01")
    found = answer("Saga", [shown(numbered)]).film
    assert (found is None) is (after != "3D")


def test_a_title_before_a_colon_needs_the_film_in_its_first_run():
    old = film(6, "Zero A.D.: The Birth of Christ", "2020-01-01")
    said = answer("ZERO A.D.", [shown(old)])
    assert said.film is None and said.against is not None and "first run" in said.against
    undated = film(7, "Zero A.D.: The Birth of Christ")
    assert answer("ZERO A.D.", [shown(undated)]).film is None
    # A whole title needs no such thing: an old film shown again at two cinemas is one film.
    assert answer("Elf", [shown(film(10719, "Elf", "2003-11-28"))]).film is not None


def test_a_cinema_that_lists_the_film_in_full_too_means_two_films():
    both = shown(ZERO, source="cineworld")
    said = answer("ZERO A.D.", [both])
    assert said.film is None and said.against is not None and "full title" in said.against
    # Of a whole title it means nothing: Cineworld lists Dune and its IMAX showings apart.
    assert answer("Dune: Part Three (IMAX)", [shown(DUNE, source="cineworld")]).film == DUNE


@pytest.mark.parametrize(
    ("film_days", "joins"),
    [
        ((date(2026, 12, 20), date(2026, 12, 26)), True),  # 7 days before
        ((date(2026, 12, 20), date(2026, 12, 25)), False),  # 8
        ((date(2027, 1, 14), date(2027, 1, 20)), True),  # 7 days after
        ((date(2027, 1, 15), date(2027, 1, 20)), False),  # 8
        ((date(2027, 1, 4), date(2027, 1, 4)), True),
    ],
)
def test_the_two_show_in_the_same_days(film_days, joins):
    assert (answer("ZERO A.D.", [shown(ZERO, film_days)]).film is not None) is joins


def test_the_film_shows_at_another_cinema():
    assert answer("ZERO A.D.", [shown(ZERO, at=HERE)]) == Answer()
    two = Shown(ZERO, {"ct"}, {HERE: JAN, THERE: (date(2027, 3, 1), date(2027, 3, 2))})
    assert answer("ZERO A.D.", [two]) == Answer(), "the other cinema's days are what count"
    two.days[ELSEWHERE] = JAN
    assert answer("ZERO A.D.", [two]).film == ZERO


def test_two_films_of_the_title_and_neither_is_joined():
    second = film(8, "Zero A.D.", "2027-01-01")
    said = answer("ZERO A.D.", [shown(ZERO), shown(second)])
    assert said.film is None and said.matches == (8, 1408207) and said.against is None


@pytest.mark.parametrize(
    ("facts", "joins"),
    [
        ({"director": "Alejandro Monteverde"}, True),
        ({"director": "Someone Else and Alejandro Monteverde"}, True),
        ({"director": "Someone Else"}, False),
        ({"runtime": 120}, True),
        ({"runtime": 121}, False),
        ({"year": 2027}, True),
        ({"year": 1999}, False),
        ({"release": date(2027, 1, 1)}, True),
        ({"release": date(2026, 12, 27)}, True),  # a week either side of the year's end
        ({"release": date(2026, 6, 1)}, False),
    ],
)
def test_a_fact_the_cinema_gives_can_stop_it(facts, joins):
    assert (answer("ZERO A.D.", [shown(ZERO)], **facts).film is not None) is joins


def test_a_reissue_by_the_cinemas_own_words_never_joins():
    said = answer("Hexed (4K Restoration)", [shown(HEXED)])
    assert said.film is None and said.against == "the cinema calls it a reissue"


# ---------------------------------------------------------------------------
# The stored programme
# ---------------------------------------------------------------------------

NOW = datetime(2026, 12, 28, 8)
DAY = date(2026, 12, 28)
END = DAY + timedelta(days=13)
CINEWORLD = BY_SLUG["cineworld-silverburn"]
ODEON = BY_SLUG["odeon-kilmarnock"]
VUE = BY_SLUG["vue-st-enoch"]


@pytest.fixture(autouse=True)
def clock(request, monkeypatch):
    if "api_session" not in request.fixturenames:
        return  # a real run keeps its lease by the real clock
    for module in (film_reads, store, refresh):
        monkeypatch.setattr(module, "utcnow", lambda: NOW)


@pytest_asyncio.fixture
async def run(api_session: AsyncSession):
    row = CinemaRefreshRun(
        trigger="test",
        adapter_version="t",
        status="running",
        started_utc=NOW,
        heartbeat_utc=NOW,
        lease_expires_utc=NOW + timedelta(minutes=10),
        request_count=0,
        bytes_received=0,
        report={},
    )
    api_session.add(row)
    await api_session.flush()
    return row


def listing(title: str, day: date = date(2027, 1, 2), key: str | None = None, **changes: Any):
    row = Showing(
        key or f"{title} {day}",
        title,
        title,
        local_start(f"{day}T19:00:00"),
        None,
        f"{day}T19:00:00",
    )
    return replace(row, **changes)


def lookup(row: Showing, venue: Venue, *found: Candidate, **changes: Any) -> Metadata:
    return Metadata(
        source=venue.source,
        film_key=row.film_key,
        fingerprint=fingerprint(row),
        fetched_utc=NOW,
        state="candidate" if found else "missing",
        rule="ac3",
        candidates=list(found),
        **changes,
    )


async def promote(db, run, venue: Venue, *rows: tuple[Showing, tuple[Candidate, ...] | None]):
    """One cinema's fortnight; each row with what its own lookup found, None for no lookup."""
    days = {DAY + timedelta(days=i) for i in range(14)}
    await store.promote(
        db,
        venue,
        Snapshot(rows=[row for row, _ in rows], observed_dates=days, observed_utc=NOW),
        DAY,
        END,
        run.id,
        {
            (venue.source, row.film_key): lookup(row, venue, *found)
            for row, found in rows
            if found is not None
        },
    )


async def stored(db, title: str) -> CinemaFilm:
    row = await db.scalar(select(CinemaFilm).where(CinemaFilm.title == title))
    assert row is not None
    return row


ZERO_LISTED = listing("ZERO A.D.")
ZERO_FULL = listing("Zero A.D.: The Birth of Christ", date(2026, 12, 30))


async def test_the_listing_becomes_its_film_everywhere_with_its_reason(api_session, run, admin):
    db = api_session
    owned = Movie(tmdb_id=ZERO.tmdb_id, title=ZERO.title, original_title=ZERO.title, year=2027)
    db.add(owned)
    await promote(db, run, CINEWORLD, (ZERO_LISTED, ()))
    await promote(db, run, ODEON, (ZERO_FULL, (ZERO,)))
    apart = await stored(db, "ZERO A.D.")
    assert apart.identity_status == "unverified" and apart.evidence["identity"]["reason"] == NO_FILM

    report = await join_listings(db, NOW)

    assert report == {
        "joined": [{"title": "ZERO A.D.", "source": "cineworld", "tmdbId": ZERO.tmdb_id}]
    }
    joined = await stored(db, "ZERO A.D.")
    assert joined.identity_status == "verified" and joined.movie_id == owned.id
    assert joined.original_year == 2027
    assert joined.first_uk_release_date == date(2027, 1, 1)
    assert joined.evidence["tmdbId"] == ZERO.tmdb_id
    assert joined.evidence["identity"] == {
        "outcome": "linked",
        "reason": "",
        "corroboration": [
            "another cinema shows Zero A.D.: The Birth of Christ in the same days, the only film "
            "that goes by this title, and TMDB has no film called ZERO A.D."
        ],
        "others": [],
    }
    [time] = (
        await db.scalars(select(CinemaScreening).where(CinemaScreening.film_id == joined.id))
    ).all()
    assert time.release_category == "newRelease"
    assert time.category_evidence["runReason"] == "UK release 1 Jan 2027 · first run"
    # One film page with both cinemas, and the listing's old address opens it.
    for venue in (CINEWORLD, ODEON):
        row = await db.get(CinemaVenue, venue.id)
        row.collection_enabled = True
    await db.flush()
    page = await film_reads.film(db, admin.id, f"listing-{joined.id}")
    assert page.film.key == f"tmdb-{ZERO.tmdb_id}" and page.film.title == ZERO.title
    assert {s.venueId for s in page.showings} == {CINEWORLD.id, ODEON.id}


@pytest.mark.parametrize("found", [None, "review", "event"])
async def test_only_a_listing_whose_lookup_found_no_film_may_join(api_session, run, found):
    """Not looked up yet, two films of the title, and an event: each is another answer."""
    db = api_session
    row, answers = listing("Hexed"), None
    if found == "review":
        answers = (film(1, "Hexed", "1993-01-22"), film(2, "Hexed", "1994-01-22"))
    elif found == "event":
        row, answers = replace(row, evidence={"combinedProgramme": True}), ()
    await promote(db, run, CINEWORLD, (row, answers))
    await promote(db, run, ODEON, (listing("Disney's Hexed"), (HEXED,)))
    before = (await stored(db, "Hexed")).identity_status
    assert await join_listings(db, NOW) == {}
    assert (await stored(db, "Hexed")).identity_status == before
    assert before == {None: "unverified", "review": "review", "event": "event"}[found]


async def test_a_joined_listing_stays_when_the_other_cinema_stops_showing_it(
    api_session, run, admin
):
    db = api_session
    await promote(db, run, CINEWORLD, (ZERO_LISTED, ()))
    await promote(db, run, ODEON, (ZERO_FULL, (ZERO,)))
    await join_listings(db, NOW)
    # The next morning ODEON lists it no more, and Cineworld as before.
    ended = await db.scalar(
        select(CinemaScreening).join(CinemaFilm).where(CinemaFilm.title == ZERO_FULL.title)
    )
    ended.starts_utc, ended.confirmation = NOW - timedelta(hours=1), "withdrawn"
    await promote(db, run, CINEWORLD, (ZERO_LISTED, ()))
    kept = await stored(db, "ZERO A.D.")
    assert kept.identity_status == "verified" and kept.evidence["tmdbId"] == ZERO.tmdb_id
    assert "in the same days" in kept.evidence["identity"]["corroboration"][0]
    # Alone on its page, it is still the film: TMDB's title, not the cinema's.
    venue = await db.get(CinemaVenue, CINEWORLD.id)
    venue.collection_enabled = True
    await db.flush()
    page = await film_reads.film(db, admin.id, f"tmdb-{ZERO.tmdb_id}")
    assert page.film.title == ZERO.title and len(page.showings) == 1
    assert (await join_listings(db, NOW))["kept"][0]["tmdbId"] == ZERO.tmdb_id
    assert (await stored(db, "ZERO A.D.")).identity_status == "verified"


async def test_a_second_film_of_the_title_parts_them(api_session, run):
    db = api_session
    await promote(db, run, CINEWORLD, (ZERO_LISTED, ()))
    await promote(db, run, ODEON, (ZERO_FULL, (ZERO,)))
    await join_listings(db, NOW)
    second = listing("Zero A.D. (Hindi)")
    await promote(db, run, VUE, (second, (film(8, "Zero A.D.", "2027-01-01"),)))
    report = await join_listings(db, NOW)
    assert report == {
        "parted": [
            {
                "title": "ZERO A.D.",
                "source": "cineworld",
                "tmdbId": ZERO.tmdb_id,
                "matches": [8, ZERO.tmdb_id],
            }
        ]
    }
    parted = await stored(db, "ZERO A.D.")
    assert parted.identity_status == "unverified" and parted.movie_id is None
    assert parted.evidence["tmdbId"] is None and "joined" not in parted.evidence
    assert parted.first_uk_release_date is None and parted.original_year is None
    assert parted.evidence["identity"]["reason"] == NO_FILM
    [time] = (
        await db.scalars(select(CinemaScreening).where(CinemaScreening.film_id == parted.id))
    ).all()
    assert time.release_category == "unclassified" and "run" not in time.category_evidence
    # Still two: it stays apart, and the report says why.
    assert (await join_listings(db, NOW))["apart"][0]["why"].startswith("more than one film")


async def test_the_listings_own_answer_and_a_changed_listing_come_first(api_session, run):
    db = api_session
    await promote(db, run, CINEWORLD, (ZERO_LISTED, ()))
    await promote(db, run, ODEON, (ZERO_FULL, (ZERO,)))
    await join_listings(db, NOW)
    # A week on TMDB has a film of the listing's own title.
    own = film(77, "Zero A.D.", "2027-01-01")
    await promote(db, run, CINEWORLD, (ZERO_LISTED, (own,)))
    found = await stored(db, "ZERO A.D.")
    assert found.evidence["tmdbId"] == 77 and "joined" not in found.evidence
    # And two: it waits for a check, joined to nothing.
    twin = film(78, "Zero A.D.", "2026-12-26")
    await promote(db, run, CINEWORLD, (ZERO_LISTED, (own, twin)))
    assert (await stored(db, "ZERO A.D.")).identity_status == "review"
    # Joined again, then the cinema names a director: a new question, so the join goes.
    await promote(db, run, CINEWORLD, (ZERO_LISTED, ()))
    await join_listings(db, NOW)
    assert (await stored(db, "ZERO A.D.")).identity_status == "verified"
    changed = replace(ZERO_LISTED, identity_facts={"director": "Someone Else"})
    await promote(db, run, CINEWORLD, (changed, ()))
    assert (await stored(db, "ZERO A.D.")).identity_status == "unverified"
    report = await join_listings(db, NOW)
    assert report["apart"][0]["why"] == "the director"


async def test_a_joined_listing_never_vouches_for_another(api_session, run):
    db = api_session
    await promote(db, run, CINEWORLD, (ZERO_LISTED, ()))
    await promote(db, run, ODEON, (ZERO_FULL, (ZERO,)))
    await join_listings(db, NOW)
    full = await db.scalar(
        select(CinemaScreening).join(CinemaFilm).where(CinemaFilm.title == ZERO_FULL.title)
    )
    full.starts_utc = NOW - timedelta(hours=1)
    await db.flush()
    await promote(db, run, VUE, (listing("Zero A.D. (Hindi)"), ()))
    assert set(await join_listings(db, NOW)) == {"kept"}
    assert (await stored(db, "Zero A.D. (Hindi)")).identity_status == "unverified"


@pytest.mark.parametrize("change", ["withdrawn", "past", "expired", "deleted"])
async def test_only_showings_to_come_count(api_session, run, change):
    db = api_session
    await promote(db, run, CINEWORLD, (ZERO_LISTED, ()))
    await promote(db, run, ODEON, (ZERO_FULL, (ZERO,)))
    full = await db.scalar(
        select(CinemaScreening).join(CinemaFilm).where(CinemaFilm.title == ZERO_FULL.title)
    )
    if change == "withdrawn":
        full.confirmation = "withdrawn"
    elif change == "past":
        full.starts_utc = NOW - timedelta(hours=1)
    elif change == "expired":
        full.source_expired = True
    else:
        full.deleted_at = NOW
    await db.flush()
    assert await join_listings(db, NOW) == {}


async def test_a_source_that_lists_a_film_once_per_showing_is_one_listing(api_session, run):
    """CinemaTimes and GFT may key a film per showing: every row of it joins, and its days are
    all of theirs together."""
    db = api_session
    gft = BY_SLUG["gft"]
    late = date(2027, 1, 9)
    rows = [
        listing("ZERO A.D.", DAY, "a", film_key="showing:a"),
        listing("ZERO A.D.", late, "b", film_key="showing:b"),
    ]
    await promote(db, run, gft, *((row, ()) for row in rows))
    first = listing(ZERO_FULL.title, DAY)
    await promote(db, run, ODEON, (first, (ZERO,)))
    assert len((await join_listings(db, NOW))["joined"]) == 2


async def test_the_imax_listing_links_by_its_own_lookup_and_its_showings_say_imax(api_session, run):
    db = api_session
    said = listing("Dune: Part Three - The IMAX Experience")
    given = listing(said.title, key="given", formats=("Format.Projection.Imax",))
    await promote(db, run, CINEWORLD, (said, (DUNE,)), (given, (DUNE,)))
    linked = await stored(db, said.title)
    assert linked.identity_status == "verified" and "joined" not in linked.evidence
    times = {
        row.source_key: row.formats
        for row in (
            await db.scalars(select(CinemaScreening).where(CinemaScreening.film_id == linked.id))
        ).all()
    }
    assert times == {said.key: ["IMAX"], "given": ["Format.Projection.Imax"]}


# ---------------------------------------------------------------------------
# In the run
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("fault", [False, True])
async def test_the_run_joins_before_the_digest_reads_and_outlives_a_fault(
    db_engine, monkeypatch, fault
):
    factory = async_sessionmaker(db_engine, expire_on_commit=False)
    now = utcnow()
    start = (now.replace(tzinfo=UTC) + timedelta(hours=2)).astimezone(LONDON)
    day = start.date()
    first_run = film(990_408_207, "AS9 Zero: The Birth", day.isoformat())
    apart = Showing("as9-a", "as9:a", "AS9 Zero", start, None, start.isoformat())
    named = replace(apart, key="as9-b", film_key="as9:b", title=first_run.title)
    rows = {CINEWORLD.slug: apart, ODEON.slug: named}
    prepared = refresh.PreparedRun(
        prepared_utc=now,
        date_from=day,
        date_to=day,
        snapshots={
            v.slug: Snapshot(
                rows=[rows[v.slug]] if v.slug in rows else [],
                observed_dates={day},
                complete_dates={day},
                observed_utc=now,
            )
            for v in VENUES
        },
        requests=10,
        decoded_bytes=100,
        metadata=[
            lookup(apart, CINEWORLD).model_copy(update={"fetched_utc": now}),
            lookup(named, ODEON, first_run).model_copy(update={"fetched_utc": now}),
        ],
    )
    async with factory() as db:
        actor = await db.scalar(select(Profile.id).where(Profile.role == UserRole.admin))
        audits = set((await db.scalars(select(AdminAction.id))).all())
    read: list[str] = []

    async def digest(*args):
        async with factory() as db:
            read.append((await stored(db, "AS9 Zero")).identity_status)

    async def broken(*args, **kwargs):
        raise RuntimeError("no")

    monkeypatch.setattr(refresh, "evaluate_run", digest)
    if fault:
        monkeypatch.setattr(refresh, "join_listings", broken)
    try:
        report = await refresh.apply_prepared(db_engine, prepared, actor)
        assert report["status"] == "healthy"
        assert read == ["unverified" if fault else "verified"]
        async with factory() as db:
            kept = await db.scalar(
                select(CinemaRefreshRun.report).order_by(CinemaRefreshRun.started_utc.desc())
            )
        assert kept["joins"] == (
            {"error": "RuntimeError"}
            if fault
            else {
                "joined": [
                    {"title": "AS9 Zero", "source": "cineworld", "tmdbId": first_run.tmdb_id}
                ]
            }
        )
    finally:
        async with factory() as db, db.begin():
            await db.execute(delete(CinemaFilm).where(CinemaFilm.source_key.like("as9:%")))
            await db.execute(delete(CinemaCoverage))
            await db.execute(delete(CinemaRefreshRun).where(CinemaRefreshRun.trigger == "manual"))
            await db.execute(delete(JobHeartbeat).where(JobHeartbeat.job == refresh.HEARTBEAT))
            await db.execute(delete(AdminAction).where(AdminAction.id.not_in(audits)))
