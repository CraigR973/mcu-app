"""Recorded public specimens and bounded anonymous transport; never contact providers."""

import asyncio
import copy
import hashlib
import json
import uuid
from collections import Counter
from dataclasses import replace
from datetime import UTC, date
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import pytest

from src.services.cinemas.collect import collect_venue
from src.services.cinemas.domain import (
    Showing,
    Snapshot,
    SourceError,
    local_start,
    release_category,
)
from src.services.cinemas.fetch import Budget, Refused
from src.services.cinemas.parsers import (
    SCIENCE_BOX_OFFICE,
    cinematimes_key,
    movie_metadata,
    parse_boxoffice,
    parse_cinematimes,
    parse_gft,
    parse_science,
    parse_vue,
    science_links,
)
from src.services.cinemas.venues import BY_SLUG, VENUES

FIXTURES = Path(__file__).parent / "fixtures" / "cinemas"


def body(name: str) -> str:
    return (FIXTURES / name).read_text()


def test_real_specimen_provenance():
    provenance = json.loads(body("provenance.json"))
    # AE4 (#355): the Omniplex's page, 8 Nov, the thirteenth specimen; #381: Kilmarnock's page
    # of 16 Nov, the fourteenth, in the shape CinemaTimes has served since 12 Nov; #409:
    # Braehead's and the Omniplex's pages of 13 Dec, the fifteenth and sixteenth, in the shape
    # since 2 Dec; #410: the IMAX's page, its box office and four of its films, 13 Dec, the
    # seventeenth to the twenty-second.
    assert len(provenance) == 22
    for name, record in provenance.items():
        assert hashlib.sha256((FIXTURES / name).read_bytes()).hexdigest() == record["fixtureSha256"]
        assert len(record["sourceSha256"]) == 64


@pytest.mark.parametrize(
    ("file", "slug", "count"),
    [
        ("kilmarnock", "odeon-kilmarnock", 137),
        ("quay", "odeon-glasgow-quay", 269),
        ("braehead", "odeon-braehead", 262),
        ("east-kilbride", "odeon-east-kilbride", 201),
    ],
)
def test_cinematimes_uses_full_html_beyond_fifty_structured_rows(file, slug, count):
    snapshot = parse_cinematimes(body(f"cinematimes-{file}.html"), BY_SLUG[slug])
    assert len(snapshot.rows) == count
    assert len(snapshot.observed_dates) == 7
    assert snapshot.complete_dates == set()
    assert snapshot.errors == []
    assert snapshot.upstream_utc is None
    assert all(r.booking and "www.odeon.co.uk" in r.booking for r in snapshot.rows)
    assert all(
        release_category(r.evidence, identity_verified=False) == "unclassified"
        for r in snapshot.rows
    )


def test_cinematimes_wrong_branch_and_disagreeing_timestamps_quarantined():
    source = body("cinematimes-braehead.html")
    with pytest.raises(SourceError, match="venue identity"):
        parse_cinematimes(source, BY_SLUG["odeon-kilmarnock"])
    # Corrupt one structured timestamp, retaining its opaque booking identity.
    source = source.replace('"startDate": "2026-', '"startDate": "2027-', 1)
    result = parse_cinematimes(source, BY_SLUG["odeon-braehead"])
    assert any("disagrees" in error for error in result.errors)
    assert len(result.rows) == 261


def test_vue_real_cinema_day_and_booking_identity():
    data = json.loads(body("vue.json"))
    result = parse_vue(data, date(2026, 10, 31), BY_SLUG["vue-st-enoch"])
    assert len(result.rows) == 19
    assert result.errors == []
    assert result.complete_dates == {date(2026, 10, 31)}
    assert all(r.start.tzinfo is not None for r in result.rows)
    corrupt = copy.deepcopy(data)
    corrupt["result"][0]["showingGroups"][0]["sessions"][0]["bookingUrl"] = (
        "/book-tickets/summary/WRONG/film/session"
    )
    rejected = parse_vue(corrupt, date(2026, 10, 31), BY_SLUG["vue-st-enoch"])
    assert rejected.errors and not rejected.complete_dates
    assert len(rejected.rows) == 18
    with pytest.raises(SourceError):
        parse_vue({"responseCode": 403, "result": []}, date(2026, 10, 31), BY_SLUG["vue-st-enoch"])


# ---------------------------------------------------------------------------
# AS9 (CT60-04): Vue lists a showing after midnight under the evening before
# ---------------------------------------------------------------------------


def _vue(day, *stamps, end=None):
    """Vue's answer for ``day``: the after-midnight listing with these starts in place of its own.

    ``vue-after-midnight.json`` is made up, in the shape of the recorded ``vue.json``: Vue's own
    answer was never kept, only the error it caused. So it is not in ``provenance.json``."""
    data = json.loads(body("vue-after-midnight.json"))
    [group] = data["result"][0]["showingGroups"]
    if stamps:
        first = group["sessions"][0]
        group["sessions"] = [
            {
                **first,
                "sessionId": str(n),
                "bookingUrl": f"/book-tickets/summary/10097/HO00020288/{n}",
                "showTimeWithTimeZone": stamp,
                "endTime": end,
            }
            for n, stamp in enumerate(stamps, 1)
        ]
    return parse_vue(data, day, BY_SLUG["vue-st-enoch"])


def test_a_vue_showing_after_midnight_is_kept_under_its_real_date():
    monday = date(2026, 11, 2)
    result = _vue(monday)
    assert result.errors == []
    late = result.rows[-1]
    assert late.key == "112772" and late.start.isoformat() == "2026-11-03T00:30:00+00:00"
    assert late.start.date() == date(2026, 11, 3) and late.booking is not None
    # The answer speaks for Monday alone: Tuesday's other showings were not asked about.
    assert result.observed_dates == result.complete_dates == {monday}


@pytest.mark.parametrize(
    ("stamp", "kept"),
    [
        ("2026-11-03T00:00:00+00:00", True),
        ("2026-11-03T04:59:00+00:00", True),
        ("2026-11-03T05:00:00+00:00", False),
        ("2026-11-03T20:00:00+00:00", False),
        ("2026-11-04T00:30:00+00:00", False),
        ("2026-11-01T00:30:00+00:00", False),
        ("2026-11-01T23:30:00+00:00", False),
        # A day's own early hours, should Vue ever list them there.
        ("2026-11-02T00:30:00+00:00", True),
    ],
)
def test_only_the_early_hours_of_the_next_day_belong_to_an_evening(stamp, kept):
    monday = date(2026, 11, 2)
    result = _vue(monday, "2026-11-02T20:00:00+00:00", stamp)
    assert len(result.rows) == 1 + kept
    assert bool(result.errors) is not kept
    assert result.complete_dates == ({monday} if kept else set())
    assert result.observed_dates == {monday}


@pytest.mark.parametrize(
    ("day", "stamp", "local", "end"),
    [
        # The clocks go back at 02:00 on 25 Oct: 01:30 comes twice, and the offset says which.
        (date(2026, 10, 24), "2026-10-25T01:30:00+01:00", "2026-10-25T01:30:00+01:00", None),
        (date(2026, 10, 24), "2026-10-25T01:30:00+00:00", "2026-10-25T01:30:00+00:00", None),
        # They go forward at 01:00 on 28 Mar: 04:30 is still the early hours, by the clock.
        (date(2027, 3, 27), "2027-03-28T04:30:00+01:00", "2027-03-28T04:30:00+01:00", None),
        # An end inside the repeated hour could be either: the showing is kept without one.
        (
            date(2026, 10, 24),
            "2026-10-25T00:15:00+01:00",
            "2026-10-25T00:15:00+01:00",
            "2026-10-25T01:45:00",
        ),
    ],
)
def test_the_nights_the_clocks_change(day, stamp, local, end):
    result = _vue(day, stamp, end=end)
    assert result.errors == [] and result.complete_dates == {day}
    [row] = result.rows
    assert row.start.isoformat() == local and row.end is None


def test_a_vue_end_that_is_not_a_time_is_still_an_error():
    result = _vue(date(2026, 11, 2), "2026-11-03T00:30:00+00:00", end="late")
    assert result.errors and not result.rows


@pytest.mark.parametrize(
    ("source", "slug", "count"),
    [
        ("everyman", "everyman-glasgow", 6),
        ("cineworld", "cineworld-silverburn", 19),
    ],
)
def test_boxoffice_joins_real_ids_and_preserves_partial_horizon(source, slug, count):
    data = json.loads(body(source + "-schedule.json"))
    metadata = movie_metadata(json.loads(body(source + "-metadata.json")))
    result = parse_boxoffice(data, metadata, BY_SLUG[slug])
    assert len(result.rows) == count and result.errors == []
    assert result.observed_dates and not result.complete_dates
    # These real metadata records have null release dates. Do not infer a year/run
    # from a programme title, date of showing or current calendar year.
    assert all(r.source_release is None for r in result.rows)
    assert all(r.booking for r in result.rows)
    # IDs without matching metadata cannot become a nameless, apparently complete day.
    missing = parse_boxoffice(data, {}, BY_SLUG[slug])
    assert missing.rows == [] and missing.errors and not missing.complete_dates


def test_gft_and_imax_real_dates_no_title_merging_or_global_completeness():
    gft = parse_gft(body("gft.html"))
    assert len(gft.rows) == 20 and not gft.errors
    assert len({r.film_key for r in gft.rows}) == len(gft.rows)
    assert all(r.strength == "weak" for r in gft.rows)
    imax = parse_science(
        body("science-event.html"), "https://www.tickettailor.com/events/gscimax/2456601"
    )
    assert len(imax.rows) == 6 and not imax.errors
    assert not imax.complete_dates and not gft.complete_dates
    assert all(r.formats == ("IMAX",) for r in imax.rows)
    assert all(r.start.astimezone(UTC).hour == r.start.hour for r in imax.rows)


@pytest.mark.parametrize("stamp", ["2026-03-29T01:30:00", "2026-10-25T01:30:00"])
def test_dst_gaps_and_folds_require_corroboration(stamp):
    with pytest.raises(SourceError, match="Ambiguous or nonexistent"):
        local_start(stamp)


def test_dst_offset_and_structured_corroboration():
    summer = local_start("2026-07-01T20:00:00")
    assert summer.astimezone(UTC).hour == 19
    second_fold = local_start("2026-10-25T01:30:00", explicit_utc="2026-10-25T01:30:00Z")
    assert second_fold.fold == 1
    with pytest.raises(SourceError, match="disagrees"):
        local_start("2026-07-01T20:00:00", explicit_utc="2026-07-01T20:00:00Z")


def test_new_and_returning_need_evidence_and_identity_independent_of_age():
    evidence = {
        "run": "returning",
        "sourceUrl": BY_SLUG["gft"].programme_url,
        "quote": "Returning for another run",
    }
    assert release_category(evidence, identity_verified=True) == "olderFilm"
    assert release_category(evidence, identity_verified=False) == "unclassified"
    assert (
        release_category({**evidence, "run": "firstUkTheatrical"}, identity_verified=True)
        == "newRelease"
    )
    for change in [
        {"conflict": True},
        {"combinedProgramme": True},
        {"quote": ""},
        {"sourceUrl": "https://attacker.example/"},
        {"run": "2026"},
    ]:
        assert release_category({**evidence, **change}, identity_verified=True) == "unclassified"
    assert release_category({}, identity_verified=True) == "unclassified"


def test_conflicting_or_replayed_showings():
    row = Showing("1", "1", "Film", local_start("2026-11-04T20:00"), None, "2026-11-04T20:00")
    snapshot = Snapshot(rows=[row, row])
    snapshot.validate()
    assert snapshot.rows == [row]
    with pytest.raises(SourceError, match="conflicting source rows"):
        Snapshot(rows=[row, replace(row, start=local_start("2026-11-04T21:00"))]).validate()
    with pytest.raises(SourceError, match="conflicting identities"):
        Snapshot(rows=[row, replace(row, key="2", title="A remake")]).validate()


def test_science_discovery_never_follows_checkout_or_untrusted_hosts():
    links = science_links(
        """<a href="https://www.tickettailor.com/events/gscimax/123">one</a>
        <a href="https://www.tickettailor.com/checkout/view-event/id/123">checkout</a>
        <a href="https://evil.example/events/gscimax/123">evil</a>""",
        BY_SLUG["science-centre-imax"].programme_url,
    )
    assert links == ["https://www.tickettailor.com/events/gscimax/123"]


@pytest.mark.asyncio
async def test_transport_stops_refused_host_without_retry_or_other_branch():
    seen = []

    async def handler(request):
        seen.append(str(request.url))
        return httpx.Response(403)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        fetch = Budget(client)
        first = await collect_venue(
            BY_SLUG["odeon-braehead"], date(2026, 11, 1), date(2026, 11, 7), fetch
        )
        second = await collect_venue(
            BY_SLUG["odeon-kilmarnock"], date(2026, 11, 1), date(2026, 11, 7), fetch
        )
        assert first.failed and second.failed
        assert first.refused_host == second.refused_host == "cinematimes.com"
        assert fetch.requests == len(seen) == 1


@pytest.mark.asyncio
async def test_transport_bounds_redirect_challenge_body_requests_and_hosts():
    async def handler(request):
        if request.url.path == "/redirect":
            return httpx.Response(302, headers={"Location": "https://evil.example"})
        if request.url.path == "/challenge":
            return httpx.Response(200, text="<title>Just a moment</title>")
        return httpx.Response(200, content=b"x" * (2 * 1024 * 1024 + 1))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        fetch = Budget(client)
        for url, message in [
            ("https://evil.example/", "Unexpected"),
            ("https://www.myvue.com/redirect", "302"),
            ("https://www.everymancinema.com/large", "body limit"),
        ]:
            with pytest.raises(SourceError, match=message):
                await fetch.get(url)
        with pytest.raises(Refused):
            await fetch.get("https://cinematimes.com/challenge")
        fetch.requests = 120
        with pytest.raises(SourceError, match="limit"):
            await fetch.get("https://www.glasgowfilm.org/")


@pytest.mark.asyncio
async def test_transport_host_spacing_and_global_concurrency():
    starts = []
    active = maximum = 0

    async def handler(request):
        nonlocal active, maximum
        active += 1
        maximum = max(maximum, active)
        starts.append((request.url.host, asyncio.get_running_loop().time()))
        await asyncio.sleep(0.02)
        active -= 1
        return httpx.Response(200, text="programme")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        fetch = Budget(client)
        await asyncio.gather(
            *(
                fetch.get(url)
                for url in [
                    "https://www.myvue.com/one",
                    "https://www.myvue.com/two",
                    "https://cinematimes.com/",
                    "https://www.glasgowfilm.org/",
                ]
            )
        )
    vue = [t for host, t in starts if host == "www.myvue.com"]
    assert vue[1] - vue[0] >= 0.99
    assert maximum <= 2


# --- AE4 (#355): the Omniplex on Renfrew Street, read from its CinemaTimes page --------------

OMNIPLEX = BY_SLUG["omniplex-glasgow-renfrew-street"]


def test_the_omniplex_reads_its_own_cinematimes_page():
    snapshot = parse_cinematimes(body("cinematimes-omniplex-renfrew.html"), OMNIPLEX)
    assert len(snapshot.rows) == 274 and not snapshot.errors
    assert len(snapshot.observed_dates) == 7
    assert snapshot.source_update_label == "Times from Omniplex, updated Sunday 13:36"
    first = snapshot.rows[0]
    assert first.key == "omniplex-glasgow-renfrew-street-5703" and first.title == "Clayface"
    assert (
        first.booking
        == "https://www.omniplexcinemas.co.uk/booking/seats/glasgow-renfrew-street/5703"
    )
    assert first.film_key == "/uk/glasgow/movies/clayface/"
    assert len({row.key for row in snapshot.rows}) == 274
    # Its big screen is MAXX; everything else is standard.
    assert sum(row.formats == ("maxx",) for row in snapshot.rows) == 83
    # Another branch's identity on the page is refused, as for the ODEONs.
    with pytest.raises(SourceError, match="identity"):
        parse_cinematimes(body("cinematimes-omniplex-renfrew.html"), BY_SLUG["odeon-braehead"])


def test_the_omniplex_refuses_a_booking_link_to_any_other_host_or_branch():
    page = body("cinematimes-omniplex-renfrew.html")
    first = "https://www.omniplexcinemas.co.uk/booking/seats/glasgow-renfrew-street/5703"
    for wrong in (
        "https://evil.example/booking/seats/glasgow-renfrew-street/5703",
        "https://www.odeon.co.uk/ticketing/seat-picker/?showtimeId=615-5703",
        "https://www.omniplexcinemas.co.uk/booking/seats/belfast/5703",
    ):
        # The time button's own link; the same URL also sits in the page's structured data.
        snapshot = parse_cinematimes(
            page.replace(f'href="{first}"', f'href="{wrong}"', 1), OMNIPLEX
        )
        assert len(snapshot.rows) == 273 and len(snapshot.errors) == 1
        assert all(row.key != "omniplex-glasgow-renfrew-street-5703" for row in snapshot.rows)


def test_each_cinematimes_operator_keys_its_showings_by_its_own_rule():
    odeon = BY_SLUG["odeon-braehead"]
    url = "https://www.odeon.co.uk/ticketing/seat-picker/?showtimeId=615-12345"
    assert cinematimes_key(url, odeon) == "615-12345"
    with pytest.raises(SourceError, match="another venue"):
        cinematimes_key(url.replace("615-", "019-"), odeon)
    omni = "https://www.omniplexcinemas.co.uk/booking/seats/glasgow-renfrew-street/5703"
    assert cinematimes_key(omni, OMNIPLEX) == "omniplex-glasgow-renfrew-street-5703"
    with pytest.raises(SourceError, match="another venue"):
        cinematimes_key(omni + "?cinema=other", OMNIPLEX)
    with pytest.raises(SourceError, match="Unexpected Omniplex"):
        cinematimes_key(url, OMNIPLEX)


def test_ten_venues_with_the_omniplex_last_and_its_stable_id():
    assert len(VENUES) == 10 and VENUES[-1] is OMNIPLEX
    assert OMNIPLEX.source == "cinematimes"
    assert OMNIPLEX.programme_url == (
        "https://cinematimes.com/uk/glasgow/cinemas/omniplex-glasgow-renfrew-street-city/"
    )
    assert str(OMNIPLEX.id) == str(uuid.uuid5(uuid.NAMESPACE_URL, "mcu:cinema:" + OMNIPLEX.slug))


# --- #381, the ODEON fast lane: CinemaTimes's page shape since 12 Nov ------------------------

KILMARNOCK_NOW = "cinematimes-kilmarnock-2026-11-16.html"
KILMARNOCK_PAGE = "https://cinematimes.com/uk/glasgow/cinemas/odeon-kilmarnock/"


def test_an_odeon_page_that_states_its_theatre_twice_is_read():
    """From 12 Nov each ODEON page splits its one theatre across two blocks with one ``@id``.

    The guard refused all four every morning until #381; the page is still this branch's.
    """
    page = body(KILMARNOCK_NOW)
    assert page.count('"@type": "MovieTheater"') == 2
    assert page.count(f'"@id": "{KILMARNOCK_PAGE}#theater"') == 2
    snapshot = parse_cinematimes(page, BY_SLUG["odeon-kilmarnock"])
    assert len(snapshot.rows) == 163 and snapshot.errors == []
    assert len(snapshot.observed_dates) == 10
    assert snapshot.source_update_label == "Times from ODEON, updated Monday 01:17"
    assert all(row.key.startswith("019-") for row in snapshot.rows)
    first = snapshot.rows[0]
    assert (first.key, first.title, first.film_key) == (
        "019-72627",
        "Clayface",
        "/uk/glasgow/movies/clayface/",
    )


@pytest.mark.parametrize("other", [v.slug for v in VENUES if v.source == "cinematimes"])
def test_the_new_page_shape_is_still_refused_as_any_other_branch(other):
    if other == "odeon-kilmarnock":
        return
    with pytest.raises(SourceError, match="venue identity"):
        parse_cinematimes(body(KILMARNOCK_NOW), BY_SLUG[other])


_SECOND = (
    '<script type="application/ld+json">{"@context": "https://schema.org", '
    '"@type": "MovieTheater", "@id": "'
    + KILMARNOCK_PAGE
    + '#theater", "name": "ODEON Kilmarnock", "url": "'
    + KILMARNOCK_PAGE
    + '"}</script></head>'
)


@pytest.mark.parametrize(
    ("change", "why"),
    [
        # A second theatre: another branch's node, under its own page.
        (
            lambda n: (
                n.replace("odeon-kilmarnock/#theater", "odeon-braehead-renfrew/#theater")
                .replace('"ODEON Kilmarnock"', '"ODEON Braehead"')
                .replace(f'"url": "{KILMARNOCK_PAGE}"', '"url": "x"')
            ),
            "another branch",
        ),
        # The same @id but another name: not one theatre.
        (lambda n: n.replace('"ODEON Kilmarnock"', '"ODEON Braehead"'), "another name"),
        # The right name under another page's @id.
        (
            lambda n: n.replace("odeon-kilmarnock/#theater", "odeon-braehead-renfrew/#theater"),
            "another page's id",
        ),
        # The right name and @id, but a url for another page.
        (
            lambda n: n.replace(
                f'"url": "{KILMARNOCK_PAGE}"',
                '"url": "https://cinematimes.com/uk/glasgow/cinemas/odeon-braehead-renfrew/"',
            ),
            "another page's url",
        ),
        # No @id: two nodes nothing says are one.
        (lambda n: n.replace(f'"@id": "{KILMARNOCK_PAGE}#theater", ', ""), "no id"),
    ],
)
def test_a_second_theatre_node_that_is_not_this_branch_is_refused(change, why):
    page = body(KILMARNOCK_NOW)
    # Add a third node, changed; the page's own two still name the branch.
    tampered = page.replace("</head>", change(_SECOND), 1)
    assert tampered.count('"@type": "MovieTheater"') == 3, why
    with pytest.raises(SourceError, match="venue identity"):
        parse_cinematimes(tampered, BY_SLUG["odeon-kilmarnock"])


def test_one_theatre_node_is_read_as_before_and_none_is_refused():
    # The AB6 specimens' single node, no @id, still reads (the old rule, unchanged).
    assert (
        len(
            parse_cinematimes(body("cinematimes-kilmarnock.html"), BY_SLUG["odeon-kilmarnock"]).rows
        )
        == 137
    )
    page = body(KILMARNOCK_NOW).replace('"@type": "MovieTheater"', '"@type": "Place"')
    with pytest.raises(SourceError, match="venue identity"):
        parse_cinematimes(page, BY_SLUG["odeon-kilmarnock"])


def test_a_showing_booked_at_another_branch_is_still_refused_on_the_new_page():
    page = body(KILMARNOCK_NOW)
    wrong = page.replace("showtimeId=019-72627", "showtimeId=615-72627")
    snapshot = parse_cinematimes(wrong, BY_SLUG["odeon-kilmarnock"])
    assert all(row.key != "615-72627" for row in snapshot.rows)
    assert len(snapshot.rows) == 162 and len(snapshot.errors) == 1


# --- #409: CinemaTimes's page shape since 2 Dec, read by structure ----------------------------
#
# On 2 Dec each day became a ``sp-fx-list`` with ``data-sp-day`` and each film an ``article``;
# the parser looked for ``date-section`` and refused the four ODEONs and the Omniplex every
# morning to 13 Dec. It now finds a day by the date its block holds and a film by its link.

BRAEHEAD = BY_SLUG["odeon-braehead"]
BRAEHEAD_DEC = "cinematimes-braehead-2026-12-13.html"
OMNIPLEX_DEC = "cinematimes-omniplex-renfrew-2026-12-13.html"


def test_a_december_odeon_page_is_read():
    snapshot = parse_cinematimes(body(BRAEHEAD_DEC), BRAEHEAD)
    assert len(snapshot.rows) == 407 and snapshot.errors == []
    assert len({row.key for row in snapshot.rows}) == 407
    assert len(snapshot.observed_dates) == 10
    assert (min(snapshot.observed_dates), max(snapshot.observed_dates)) == (
        date(2026, 12, 13),
        date(2026, 12, 22),
    )
    assert snapshot.complete_dates == set() and snapshot.upstream_utc is None
    assert snapshot.source_update_label == "Times from ODEON, read Sunday 13:48"
    assert all(row.key.startswith("615-") for row in snapshot.rows)
    first = snapshot.rows[0]
    assert (first.key, first.title, first.film_key, first.source_local) == (
        "615-101575",
        "Arnie & Barney",
        "/uk/glasgow/movies/arnie-and-barney/",
        "2026-12-13T09:45",
    )
    assert first.booking == "https://www.odeon.co.uk/ticketing/seat-picker/?showtimeId=615-101575"
    assert Counter(f for row in snapshot.rows for f in row.formats) == {"imax": 43, "3d": 16}


def test_a_december_omniplex_page_is_read():
    snapshot = parse_cinematimes(body(OMNIPLEX_DEC), OMNIPLEX)
    assert len(snapshot.rows) == 364 and snapshot.errors == []
    assert len(snapshot.observed_dates) == 7
    assert snapshot.source_update_label == "Times from Omniplex, read Sunday 13:48"
    assert all(row.key.startswith("omniplex-glasgow-renfrew-street-") for row in snapshot.rows)
    assert sum(row.formats == ("maxx",) for row in snapshot.rows) == 102


def test_a_film_with_no_poster_is_named_by_its_title_not_its_initial():
    """A film with no poster shows its initial in the poster's link, hidden from screen
    readers. Read as a second title, it cost one showing a page on 13 Dec."""
    page = body(BRAEHEAD_DEC)
    assert 'class="sp-fph-t">R</span>' in page
    rows = [row for row in parse_cinematimes(page, BRAEHEAD).rows if row.key == "615-94711"]
    assert [(row.title, row.film_key) for row in rows] == [
        (
            "Royal Ballet And Opera 202627 The Nutcracker",
            "/uk/glasgow/movies/royal-ballet-and-opera-202627-the-nutcracker/",
        )
    ]


@pytest.mark.parametrize(
    "other", [v.slug for v in VENUES if v.source == "cinematimes" and v.slug != BRAEHEAD.slug]
)
def test_a_december_page_is_refused_as_any_other_branch(other):
    with pytest.raises(SourceError, match="venue identity"):
        parse_cinematimes(body(BRAEHEAD_DEC), BY_SLUG[other])


def test_a_showing_booked_at_another_branch_is_refused_on_the_december_page():
    page = body(BRAEHEAD_DEC).replace('showtimeId=615-101575"', 'showtimeId=019-101575"')
    snapshot = parse_cinematimes(page, BRAEHEAD)
    assert all(not row.key.endswith("-101575") for row in snapshot.rows)
    assert len(snapshot.rows) == 406 and snapshot.errors == [
        "ODEON showing belongs to another venue"
    ]


def test_a_restyled_page_with_the_same_structure_is_read_the_same():
    """Why #409 reads by structure: rename every class and tag the programme is styled with,
    and the day's own attribute, and the same showings come out."""
    page = body(BRAEHEAD_DEC)
    restyled = page
    for old, new in (
        ("sp-fx-list", "zz-day"),
        ("sp-cx-f", "zz-film"),
        ("sp-fx-pills", "zz-times"),
        ("time-button", "zz-time"),
        ("data-sp-day", "data-zz-date"),
        ("<article", "<li"),
        ("</article>", "</li>"),
        ("<h3>", "<strong>"),
        ("</h3>", "</strong>"),
    ):
        assert old in restyled
        restyled = restyled.replace(old, new)
    assert parse_cinematimes(restyled, BRAEHEAD).rows == parse_cinematimes(page, BRAEHEAD).rows


#: Each recorded page of the shapes before 2 Dec, read row for row as the parser before #409
#: read it: a digest of each showing's key, film, title, start, booking, local time and formats,
#: with the page's days, errors and update line. Change one only for a deliberate change to what
#: a page yields.
_READ_BEFORE_409 = {
    ("cinematimes-kilmarnock.html", "odeon-kilmarnock"): (
        "f3c2fadd7826862086d81ca8e788a40917e7e2aba651819672bb903b5011e4b5"
    ),
    ("cinematimes-quay.html", "odeon-glasgow-quay"): (
        "957afe32a635181c9a300dc826668694f8c5324749ef0e2bffd3e2cf8ad3c46f"
    ),
    ("cinematimes-braehead.html", "odeon-braehead"): (
        "294bd07369d96380baa7a3a74d4af44bcda1dc34c621ff6197d27924dd811244"
    ),
    ("cinematimes-east-kilbride.html", "odeon-east-kilbride"): (
        "95e5d9ad48e1cd6c60490d51e980816d00251ba387026ab764d9554fd8dc01d5"
    ),
    ("cinematimes-braehead-next.html", "odeon-braehead"): (
        "4508c24a4732b1ac6caa5b19519ca38bbc2763543e6d6fa2ddf9e93deca37d61"
    ),
    ("cinematimes-omniplex-renfrew.html", "omniplex-glasgow-renfrew-street"): (
        "0bdce443c936bbeab24e77dd71f6e11bf881ea31ef4987454eb168fef079b62e"
    ),
    ("cinematimes-kilmarnock-2026-11-16.html", "odeon-kilmarnock"): (
        "532f4693154280c3465c12a0ed6e6b26def027445674b70368bcef8a89b5db6a"
    ),
}


def _reading(snapshot: Snapshot) -> str:
    rows = [
        [
            r.key,
            r.film_key,
            r.title,
            r.start.isoformat(),
            r.booking,
            r.source_local,
            list(r.formats),
        ]
        for r in snapshot.rows
    ]
    return hashlib.sha256(
        json.dumps(
            {
                "rows": rows,
                "days": sorted(d.isoformat() for d in snapshot.observed_dates),
                "errors": snapshot.errors,
                "label": snapshot.source_update_label,
            },
            sort_keys=True,
        ).encode()
    ).hexdigest()


@pytest.mark.parametrize(("file", "slug"), list(_READ_BEFORE_409))
def test_every_earlier_page_shape_reads_row_for_row_as_before(file, slug):
    assert _reading(parse_cinematimes(body(file), BY_SLUG[slug])) == _READ_BEFORE_409[(file, slug)]


# Small pages in the 2 Dec shape, for what the specimens do not show.

_BOOK = "https://www.odeon.co.uk/ticketing/seat-picker/?showtimeId=615-"


def _times(*showings: int) -> str:
    return (
        '<div class="sp-fx-pills">'
        + "".join(
            f'<a class="sp-fx-p time-button" data-time="20:{n:02d}" data-format="standard" '
            f'href="{_BOOK}{n}"><b>20:{n:02d}</b></a>'
            for n in showings
        )
        + "</div>"
    )


def _film(href: str, title: str, *showings: int, extra: str = "") -> str:
    return (
        f'<article class="sp-cx-f"><a aria-hidden="true" href="{href}"><span>X</span></a>'
        f'<div class="sp-cx-ft"><h3><a href="{href}">{title}</a></h3>{extra}</div>'
        f"{_times(*showings)}</article>"
    )


def _day(iso: str, *films: str, attribute: str = "data-sp-day") -> str:
    return (
        f'<div class="sp-fx-list" {attribute}="{iso}">'
        f'<div data-view-panel="film">{"".join(films)}</div></div>'
    )


def _braehead(*parts: str) -> str:
    return (
        '<script type="application/ld+json">{"@type": "MovieTheater", "name": "ODEON Braehead"}'
        "</script>" + "".join(parts)
    )


HEAT = "/uk/glasgow/movies/heat/"


def test_a_film_with_no_page_of_its_own_is_named_by_its_one_link():
    """As the Omniplex's 8 Nov page named an older film with an empty link (AE4)."""
    snapshot = parse_cinematimes(
        _braehead(_day("2026-12-14", _film("", "The Man Who Fell to Earth", 1))), BRAEHEAD
    )
    assert [(r.key, r.film_key, r.title) for r in snapshot.rows] == [
        ("615-1", "showing:615-1", "The Man Who Fell to Earth")
    ]


def test_a_uk_wide_film_page_names_the_film_but_keys_it_by_its_showing():
    """Only Glasgow's film page is a film's key (AB6); the others name it, as before."""
    page = _braehead(_day("2026-12-14", _film("/uk/united-kingdom/movies/heat/", "Heat", 2)))
    assert [(r.film_key, r.title) for r in parse_cinematimes(page, BRAEHEAD).rows] == [
        ("showing:615-2", "Heat")
    ]


def test_a_link_to_another_cinema_never_names_a_film():
    also = 'Also at <a href="/uk/glasgow/cinemas/cineworld-glasgow-silverburn/">Cineworld</a>'
    page = _braehead(_day("2026-12-14", _film("", "Heat", 3, extra=also)))
    assert [r.title for r in parse_cinematimes(page, BRAEHEAD).rows] == ["Heat"]


def test_a_showing_whose_block_names_no_film_is_never_given_to_its_neighbour():
    mystery = f"<article><h3>Mystery</h3>{_times(5)}</article>"
    snapshot = parse_cinematimes(
        _braehead(_day("2026-12-14", _film(HEAT, "Heat", 4), mystery)), BRAEHEAD
    )
    assert [(r.key, r.title) for r in snapshot.rows] == [("615-4", "Heat")]
    assert snapshot.errors == ["More than one film beside a showing"]


def test_a_film_block_naming_two_films_or_two_titles_is_not_read():
    two_films = _film(HEAT, "Heat", 6, extra='<a href="/uk/glasgow/movies/ronin/">Ronin</a>')
    two_titles = _film(HEAT, "Heat", 7, extra=f'<a href="{HEAT}">Heat (1995)</a>')
    snapshot = parse_cinematimes(
        _braehead(_day("2026-12-14", two_films, two_titles, _film("", "Ronin", 8))), BRAEHEAD
    )
    assert [r.key for r in snapshot.rows] == ["615-8"]
    assert snapshot.errors == ["More than one film beside a showing", "Unclear programme title"]


def test_a_page_none_of_whose_showings_reads_is_refused():
    """Days read empty would leave each stored showing on them unconfirmed (``store``)."""
    mystery = f"<article><h3>Mystery</h3>{_times(9)}</article>"
    with pytest.raises(SourceError, match="No CinemaTimes showing could be read"):
        parse_cinematimes(_braehead(_day("2026-12-14", mystery)), BRAEHEAD)


@pytest.mark.parametrize(
    ("page", "why"),
    [
        (
            _braehead(_day("2026-12-14", _film(HEAT, "Heat", 10)), _day("2026-12-14")),
            "one date held twice",
        ),
        (
            _braehead(
                '<div data-sp-day="2026-12-14">'
                + _day("2026-12-15", _film(HEAT, "Heat", 11))
                + "</div>"
            ),
            "a day inside a day",
        ),
        (
            _braehead(
                _day("2026-12-14", _film(HEAT, "Heat", 12)),
                _day("2026-12-15", _film(HEAT, "Heat", 13), attribute="data-other-day"),
            ),
            "two kinds of dated block holding showings",
        ),
        (
            _braehead('<button data-iso="2026-12-14">Today</button>', _day("2026-12-14")),
            "no showings, and dates held two ways",
        ),
        (
            _braehead(_day("2026-12-14", _film(HEAT, "Heat", 14)).replace("12-14", "12-40")),
            "no real date",
        ),
    ],
)
def test_unclear_days_refuse_the_page(page, why):
    with pytest.raises(SourceError, match="day block"):
        parse_cinematimes(page, BRAEHEAD)


def test_a_date_on_each_film_block_refuses_the_page_rather_than_move_its_showings():
    """A showing's nearest date would then be its film's, not its day's."""
    page = body(BRAEHEAD_DEC).replace("<article ", '<article data-release="2026-12-05" ')
    with pytest.raises(SourceError, match="ambiguous"):
        parse_cinematimes(page, BRAEHEAD)
    one_day = _braehead(
        _day(
            "2026-12-14",
            _film(HEAT, "Heat", 15).replace("<article ", '<article data-release="2026-11-01" '),
            _film("", "Ronin", 16).replace("<article ", '<article data-release="2026-11-02" '),
        )
    )
    with pytest.raises(SourceError):
        parse_cinematimes(one_day, BRAEHEAD)


def test_a_showing_outside_every_day_is_not_read():
    stray = f'<a class="time-button" data-time="23:59" href="{_BOOK}999999">23:59</a>'
    snapshot = parse_cinematimes(stray + body(BRAEHEAD_DEC), BRAEHEAD)
    assert len(snapshot.rows) == 407 and all(r.key != "615-999999" for r in snapshot.rows)


def test_a_day_with_no_showings_is_still_a_day_read():
    """An empty day is observed when nothing else on the page holds a date (the E2E world)."""
    snapshot = parse_cinematimes(_braehead(_day("2026-12-14")), BRAEHEAD)
    assert snapshot.rows == [] and snapshot.errors == []
    assert snapshot.observed_dates == {date(2026, 12, 14)}


def test_the_e2e_world_serves_a_page_the_parser_reads(tmp_path):
    """The fake CinemaTimes page the browser suite runs against is in the 2 Dec shape too."""
    from tests.outside_world.cinemas import handle
    from tests.outside_world.core import World

    (tmp_path / "scenario.json").write_text(
        json.dumps({"cinemas": {"slug": "odeon-braehead", "title": "Heat", "day": "2026-12-14"}})
    )
    world = World(tmp_path)

    def page(venue):
        return handle(httpx.Request("GET", venue.programme_url), world).text

    chosen = parse_cinematimes(page(BRAEHEAD), BRAEHEAD)
    assert [(r.key, r.title, r.source_local) for r in chosen.rows] == [
        ("615-60606", "Heat", "2026-12-14T20:00")
    ]
    empty = parse_cinematimes(page(OMNIPLEX), OMNIPLEX)
    assert empty.rows == [] and empty.observed_dates == {date(2026, 12, 14)}


# #410: since December the IMAX page links its Ticket Tailor box office only by Ticket Tailor's
# short address, which the reader did not follow, so it read only the one film the page linked
# directly. The pages below are the 13 Dec specimens.
SCIENCE = BY_SLUG["science-centre-imax"]
IMAX_DEC = "science-imax-2026-12-13.html"
BOX_DEC = "science-box-office-2026-12-13.html"
#: The films the 13 Dec box office lists, with the showings each page holds.
DUNE = {"2409291": 2, "2482702": 20, "2526529": 2}
#: The one film the IMAX page linked directly, its last showing past by that evening.
POLAR = "2470370"


def _science_event(event_id: str) -> str:
    return body(f"science-event-{event_id}-2026-12-13.html")


def test_short_ticket_tailor_links_are_read_at_the_address_they_redirect_to():
    links = science_links(
        """<a href="https://buytickets.at/gscimax">box office</a>
        <a href="https://buytickets.at/gscimax/">box office</a>
        <a href="https://www.tickettailor.com/events/gscimax">box office</a>
        <a href="https://buytickets.at/gscimax/2482702">a film</a>
        <a href="https://buytickets.at/gscimax/2482702/">the same film</a>
        <a href="https://www.tickettailor.com/events/gscimax/2482702/">the same film</a>
        <a href="http://buytickets.at/gscimax/">not https</a>
        <a href="https://buytickets.at/otherbox/">another box office</a>
        <a href="https://buytickets.at/gscimax/2482702/select-date">checkout</a>
        <a href="https://someone@buytickets.at/gscimax/">credentials</a>
        <a href="https://buytickets.at:8443/gscimax/">another port</a>
        <a href="https://evil.example/gscimax/">evil</a>""",
        SCIENCE.programme_url,
    )
    assert links == [SCIENCE_BOX_OFFICE, SCIENCE_BOX_OFFICE + "2482702"]


def test_the_december_imax_page_links_its_box_office_by_the_short_address():
    assert science_links(body(IMAX_DEC), SCIENCE.programme_url) == [
        SCIENCE_BOX_OFFICE,
        SCIENCE_BOX_OFFICE + POLAR,
    ]


def test_the_december_box_office_lists_three_imax_films():
    assert science_links(body(BOX_DEC), SCIENCE_BOX_OFFICE) == [
        SCIENCE_BOX_OFFICE,
        *(SCIENCE_BOX_OFFICE + event_id for event_id in sorted(DUNE)),
    ]


@pytest.mark.parametrize(("event_id", "count"), list(DUNE.items()))
def test_a_december_imax_film_is_read(event_id, count):
    result = parse_science(_science_event(event_id), SCIENCE_BOX_OFFICE + event_id)
    assert len(result.rows) == count and not result.errors
    assert {r.film_key for r in result.rows} == {event_id}
    assert all(r.formats == ("IMAX",) for r in result.rows)
    assert all(r.booking == SCIENCE_BOX_OFFICE + event_id for r in result.rows)


def test_a_finished_imax_film_reads_no_showings_and_says_so():
    result = parse_science(_science_event(POLAR), SCIENCE_BOX_OFFICE + POLAR)
    assert result.rows == [] and not result.observed_dates
    assert result.errors == ["Event structured dates unavailable; not a complete empty programme"]


def _science_world(pages: dict[str, str]):
    seen: list[str] = []

    async def handler(request):
        seen.append(str(request.url))
        page = pages.get(str(request.url))
        return httpx.Response(200, text=page) if page is not None else httpx.Response(404)

    return seen, handler


def _science_pages() -> dict[str, str]:
    return {
        SCIENCE.programme_url: body(IMAX_DEC),
        SCIENCE_BOX_OFFICE: body(BOX_DEC),
        **{SCIENCE_BOX_OFFICE + x: _science_event(x) for x in [*DUNE, POLAR]},
    }


@pytest.mark.asyncio
async def test_the_imax_is_read_through_its_box_office():
    seen, handler = _science_world(_science_pages())
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        result = await collect_venue(
            SCIENCE, date(2026, 12, 13), date(2026, 12, 26), Budget(client)
        )
    assert not result.failed
    assert Counter(r.film_key for r in result.rows) == DUNE
    assert result.errors == ["Event structured dates unavailable; not a complete empty programme"]
    # Each page once, the box office first; the short address itself is never fetched.
    assert seen[:2] == [SCIENCE.programme_url, SCIENCE_BOX_OFFICE]
    assert len(seen) == len(set(seen)) == 6
    assert {urlsplit(url).hostname for url in seen} == {
        "www.glasgowsciencecentre.org",
        "www.tickettailor.com",
    }


@pytest.mark.asyncio
async def test_the_box_office_is_read_when_the_imax_page_links_none():
    pages = _science_pages()
    pages[SCIENCE.programme_url] = '<a href="/whats-on/">What\'s on</a>'
    seen, handler = _science_world(pages)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        result = await collect_venue(
            SCIENCE, date(2026, 12, 13), date(2026, 12, 26), Budget(client)
        )
    assert not result.failed
    assert Counter(r.film_key for r in result.rows) == DUNE
    assert result.errors == ["Science Centre public event discovery unavailable"]
    assert SCIENCE_BOX_OFFICE + POLAR not in seen


@pytest.mark.asyncio
async def test_a_box_office_that_cannot_be_read_fails_the_imax_loudly():
    pages = _science_pages()
    del pages[SCIENCE_BOX_OFFICE]
    seen, handler = _science_world(pages)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        result = await collect_venue(
            SCIENCE, date(2026, 12, 13), date(2026, 12, 26), Budget(client)
        )
    assert result.failed and result.rows == []
    assert result.errors == ["SourceError: Programme HTTP 404; no retry/redirect"]
