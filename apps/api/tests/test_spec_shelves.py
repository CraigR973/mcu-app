"""The Disc specs queue, shelf by shelf — Batch AI2 (`DECISIONS.md` #406)."""

from __future__ import annotations

import random
import uuid
from datetime import date

from src.models.specs_backfill import SpecCandidate
from src.services.specs.shelves import Place, page_facts, standard_pick


def _page(title: str, *, released: str = "", matches: bool = True) -> SpecCandidate:
    return SpecCandidate(
        id=uuid.uuid4(),
        lookup_id=uuid.uuid4(),
        url=f"https://www.blu-ray.com/movies/Made-Up-Blu-ray/{random.randint(1, 999_999)}/",
        title=title,
        snippet=f"Made Up Blu-ray Release Date {released}." if released else "Made Up Blu-ray.",
        rank=0,
        matches=matches,
        origin="search",
    )


def test_shelves_come_in_the_collections_order() -> None:
    places = [
        Place(None, None),
        Place("Craig's house", None),
        Place("Garage", None),
        Place("Lounge", "Right"),
        Place("Back", "1st"),
        Place("Front", "10th"),
        Place("Lounge", "Left"),
        Place("Front", "2nd"),
        Place("Front", "1st"),
    ]
    random.Random(406).shuffle(places)

    assert [place.label for place in sorted(places, key=lambda place: place.order)] == [
        "Front, 1st shelf",
        "Front, 2nd shelf",
        "Front, 10th shelf",
        "Back, 1st shelf",
        "Lounge, Left hand side",
        "Lounge, Right hand side",
        "Garage",
        "Craig's house",
        "Unfiled",
    ]


def test_a_place_survives_its_query_value() -> None:
    for place in (Place("Front", "1st"), Place("Garage", None), Place(None, None)):
        assert Place.from_key(place.key) == place
    assert Place("Front", "1st").key == "Front|1st"


def test_a_page_says_its_edition_label_date_and_whether_it_is_packaging() -> None:
    limited = page_facts(
        _page(
            "Pushover Blu-ray (Indicator Series | Limited Edition) (United Kingdom)",
            released="May 2, 2011",
        )
    )
    assert (limited.standard, limited.edition, limited.label) == (
        False,
        "Limited Edition",
        "Indicator",
    )
    assert (limited.released, limited.packaging) == (date(2011, 5, 2), False)

    standard = page_facts(_page("Pushover 4K Blu-ray (4K Ultra HD + Blu-ray) (United Kingdom)"))
    assert (standard.standard, standard.edition, standard.label, standard.released) == (
        True,
        None,
        None,
        None,
    )

    steelbook = page_facts(_page("Pushover Blu-ray (Zavvi Exclusive SteelBook) (United Kingdom)"))
    assert (steelbook.edition, steelbook.packaging) == ("Zavvi Exclusive SteelBook", True)


def test_a_shelf_tap_takes_the_one_release_beside_packaging_only() -> None:
    plain = _page("Pushover Blu-ray (United Kingdom)", released="May 2, 2011")
    steelbook = _page("Pushover Blu-ray (SteelBook) (United Kingdom)", released="May 2, 2011")
    metalpak = _page("Pushover Blu-ray (MetalPak) (United Kingdom)")
    reissue = _page("Pushover Blu-ray (Re-issue) (United Kingdom)", released="June 1, 2015")
    other_film = _page("Pushover Blu-ray (United Kingdom)", matches=False)
    catalogued = date(2026, 9, 20)

    assert standard_pick([steelbook, plain, metalpak, other_film], catalogued) is plain
    # Two releases that are not packaging: a person picks.
    assert standard_pick([plain, reissue, steelbook], catalogued) is None
    # Only packaging, or nothing beside it: not the shelf's to take.
    assert standard_pick([steelbook, metalpak], catalogued) is None
    assert standard_pick([plain], catalogued) is None
    # A release out after the copy was catalogued is not a choice.
    assert standard_pick([plain, reissue, steelbook], date(2014, 1, 1)) is plain
