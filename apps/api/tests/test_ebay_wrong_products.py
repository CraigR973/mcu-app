"""The 25 wrong products the deal scan found, refused — Batch X1's guard (MK47-01).

`docs/reviews/BATCH_43-48_EVIDENCE.md`, section 1, lists the stored deals of 26 Sep–9 Oct
that were another product: another film of the same name, a disc with no case, a Blu-ray
filed as a 4K, a Region A disc. Each title here is **crafted** around the tell the evidence
quotes, not copied from eBay, and goes through the scan's own path (`Catalogue.named_in`,
which calls the matcher) for the film it was filed under. Each fails when its rule is
reverted.

**Three carry nothing a title rule can use** (*Maggie* and the two *Titanic* 3D sets). For
them the defence is the push and the card naming the listing's own title and condition,
which the last tests pin.

Alongside them, the titles the rules must still let through: the film's own year, a
Region B or region-free disc, a film whose title holds one of the rules' words.
"""

from __future__ import annotations

import uuid
from decimal import Decimal

import pytest

from src.ebay.matching import Listing, PeopleIndex, match, name_key
from src.services.ebay_watch.catalogue import Catalogue, CatalogueFilm
from src.services.ebay_watch.listings import ScanListing
from src.services.ebay_watch.refs import DealFigure
from src.services.ebay_watch.runs import deal_alert
from src.services.ebay_watch.scan import Find


def _film(title: str, year: int) -> CatalogueFilm:
    # Owned on DVD, so either disc format would be an upgrade the scan considers.
    return CatalogueFilm(
        movie_id=uuid.uuid4(),
        tmdb_id=1,
        title=title,
        year=year,
        wanted=False,
        preferred_format=None,
        best_owned=2,
    )


def _listing(title: str, *, condition_id: str = "1000") -> Listing:
    return Listing(
        item_id="v1|1|0",
        title=title,
        price=Decimal("5.00"),
        currency="GBP",
        condition_id=condition_id,
        web_url="https://www.ebay.co.uk/itm/1",
        leaf_category_ids=("617",),
        country="GB",
        item_group_type=None,
    )


def _named(film: CatalogueFilm, title: str) -> tuple[CatalogueFilm, str] | None:
    catalogue = Catalogue()
    catalogue.add(film)
    return catalogue.named_in(_listing(title))


# (filed under, its year, a crafted title carrying the evidence's tell, the rule that refuses it)
REFUSED = [
    ("Dunkirk", 1958, "Dunkirk (2017) 4K Ultra HD Blu-ray Nolan", "year"),
    ("We're No Angels", 1955, "We're No Angels Blu-ray REGION A Bogart", "region"),
    ("Halloween", 1978, "Halloween 2018 4K UHD Steelbook damaged base", "year"),
    ("if....", 1968, "IF Blu-ray (2024) family film", "year, past a format word"),
    ("X-Men: Days of Future Past", 2014, "X-Men Days of Future Past 4K UHD NO CASE", "incomplete"),
    ("Contagion", 2011, "Contagion 4K UHD DISC ONLY NO CASE", "incomplete"),
    ("Halloween", 1978, "Halloween (2018) 4K Ultra HD DISC ONLY", "year, incomplete"),
    ("Despicable Me", 2010, "Despicable Me 4K UHD Disc Only No Case", "incomplete"),
    ("Air Force One", 1997, "Air Force One 4K UHD Blu-ray US disc NO CASE", "incomplete"),
    ("Source Code", 2011, "Source Code 4K Ultra HD no case", "incomplete"),
    ("San Andreas", 2015, "San Andreas 4K UHD no case", "incomplete"),
    ("Road House", 1948, "Road House 1989 4K UHD", "year"),
    (
        "Invasion of the Body Snatchers",
        1956,
        "Invasion of the Body Snatchers (1978) Blu-ray",
        "year",
    ),
    ("Night of the Living Dead", 1968, "Night of the Living Dead (1990) 4K Ultra HD", "year"),
    ("Wonder Woman", 2017, "Wonder Woman 1984 4K UHD Disc Only", "year, incomplete"),
    ("My Fair Lady", 1964, "My Fair Lady 1964 4K UHD DISC ONLY", "incomplete"),
    ("Mary, Queen of Scots", 1971, "Mary Queen of Scots Blu-ray (2019) new", "year, past a format"),
    ("The Monster Squad", 1987, "The Monster Squad Blu-ray Region A", "region"),
    (
        "The Day the Earth Stood Still",
        1951,
        "The Day the Earth Stood Still [Blu-ray] [2008]",
        "year",
    ),
    # AS3 (MK61-03): 24 Dec's push, the 2012 film filed under the 1968 one at -61%. "3D" stood
    # before the subtitle and ended the window, so "Re-animation" was never read.
    (
        "Night of the Living Dead",
        1968,
        "Night of the Living Dead 3D - Re-animation Blu-Ray DVD.. EXCELLENT CONDITION",
        "subtitle, past 3D",
    ),
    ("Night of the Living Dead", 1968, "Night of the Living Dead 3D: Re-Animation Blu-ray", "3D"),
    # AV1 (D63-01): 30 Dec's push, the 2005 film filed under Hitchcock's at 66% under. The rating
    # and two actors stood between the title and the year, so the year was never read.
    (
        "Mr. & Mrs. Smith",
        1941,
        "20th Century Fox Mr. & Mrs. Smith Blu-ray (15) Pitt Jolie 2005 Region B",
        "year, past the cast",
    ),
    ("Halloween", 1978, "Halloween 4K UHD Jamie Lee Curtis Blumhouse 2018", "year, at the end"),
    # Jaws 3-D, sold as "Jaws 3D": the year is the only word that says so.
    ("Jaws", 1975, "Jaws 3D - HD Blu Ray - SteelBook - NEW & SEALED - (1983)", "year, at the end"),
    # Beside an edition word, but no Blu-ray was sold in 1998: it can only be the film's.
    ("Psycho", 1960, "Psycho Blu-ray Special Edition 1998", "year before the format"),
]


@pytest.mark.parametrize(("film_title", "year", "title", "rule"), REFUSED)
def test_a_wrong_product_is_refused(film_title: str, year: int, title: str, rule: str) -> None:
    assert _named(_film(film_title, year), title) is None, rule


@pytest.mark.parametrize(
    ("film_title", "year", "title"),
    [
        ("A Clockwork Orange", 1971, "A Clockwork Orange Blu-ray Not a 4K Blu-ray release"),
        ("Army of Darkness", 1992, "Army of Darkness Blu-ray REMASTERED IN 4K"),
        ("The Thing", 1982, "The Thing Blu-ray 4K Restoration"),
        ("Jaws", 1975, "Jaws Blu-ray not 4K"),
    ],
)
def test_a_blu_ray_that_names_4k_is_not_a_4k(film_title: str, year: int, title: str) -> None:
    film = _film(film_title, year)
    assert _named(film, title) == (film, "blu_ray")


@pytest.mark.parametrize(
    ("film_title", "year", "title", "format_code"),
    [
        # The film's own year, or one either side (a UK disc's year is often its release).
        ("Halloween", 1978, "Halloween (1978) 4K UHD Steelbook", "4k_uhd"),
        ("Wonder Woman", 2017, "Wonder Woman 4K UHD (2017)", "4k_uhd"),
        (
            "Star Wars: The Force Awakens",
            2015,
            "Star Wars: The Force Awakens Blu-Ray (2016)",
            "blu_ray",
        ),
        # A year past an edition word is not read: it may be when the steelbook came out.
        ("Halloween", 1978, "Halloween 4K UHD Steelbook 2018", "4k_uhd"),
        # AV1: a later year beside a word about the disc's own release is still not read, a run's
        # size is not a year, and the film's own year anywhere settles it.
        ("Jaws", 1975, "Jaws 40th Anniversary 2015 Blu-ray", "blu_ray"),
        ("Jaws", 1975, "JAWS STEELBOOK BLU RAY WITH J CARD 2012 RELEASE", "blu_ray"),
        ("Jaws", 1975, "Jaws 4K UHD Roy Scheider limited to 2000 copies", "4k_uhd"),
        ("Jaws", 1975, "Jaws Blu-ray Steven Spielberg 1975 film 2012 disc", "blu_ray"),
        ("Blade Runner 2049", 2017, "Blade Runner 2049 Blu-ray Gosling Ford 15 2017", "blu_ray"),
        ("Wonder Woman 1984", 2020, "Wonder Woman 1984 4K UHD Gal Gadot", "4k_uhd"),
        # Region B plays in the UK, and so does a disc for every region.
        ("Suspiria", 1977, "Suspiria Blu-ray German import Region B", "blu_ray"),
        ("The Monster Squad", 1987, "The Monster Squad Blu-ray Region A B C", "blu_ray"),
        ("The Monster Squad", 1987, "The Monster Squad Blu-ray Region Free", "blu_ray"),
        # A 4K disc plays anywhere, whatever region its bundled Blu-ray is.
        ("The Monster Squad", 1987, "The Monster Squad 4K UHD Region A", "4k_uhd"),
        # A rule's word inside the film's own title is the title.
        ("The Empty Man", 2020, "The Empty Man Blu-ray", "blu_ray"),
        ("Fargo", 1996, "Fargo Blu-ray Coen brothers", "blu_ray"),
        # A US import that states no region is passed (X1's call, DECISIONS #258).
        ("Near Dark", 1987, "Near Dark Blu-ray US import", "blu_ray"),
        # AS3: a genuine 3D disc of a film that had one is the film: "3D" followed by words
        # about the disc still ends the window. So is a film with "3D" in its own title.
        ("Avatar", 2009, "Avatar 3D Blu-ray + 2D Blu-ray", "blu_ray"),
        ("Avatar", 2009, "Avatar 3D Limited Edition Blu-ray", "blu_ray"),
        ("Piranha 3D", 2010, "Piranha 3D Blu-ray", "blu_ray"),
    ],
)
def test_the_right_disc_still_matches(
    film_title: str, year: int, title: str, format_code: str
) -> None:
    film = _film(film_title, year)
    assert _named(film, title) == (film, format_code)


@pytest.mark.parametrize(
    "title",
    [
        "Fargo Season 1 Blu-ray",
        "Fargo The Complete Series Blu-ray",
        "Fargo Series 3 Blu-ray",
    ],
)
def test_television_is_not_the_film(title: str) -> None:
    assert _named(_film("Fargo", 1996), title) is None


def test_the_year_rule_applies_only_when_a_year_is_known() -> None:
    """The film page's estimator passes no year, and keeps its answers (fixtures unchanged)."""
    listing = _listing("Halloween (2018) 4K UHD")
    assert match(listing, film_title="Halloween").ok
    assert not match(listing, film_title="Halloween", film_year=1978).ok


def test_a_late_year_is_not_read_for_a_series() -> None:
    """A series runs for years, and its box says when the last one was (AV1)."""
    listing = _listing("Blue Planet II Blu-ray David Attenborough 2020")
    assert match(listing, film_title="Blue Planet II", film_year=2017, is_series=True).ok
    assert not match(listing, film_title="Blue Planet II", film_year=2017).ok


# ---------------------------------------------------------------------------
# The three no title rule can tell apart: the push names the listing
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("film_title", "year", "title"),
    [
        ("The 'Maggie'", 1954, "Maggie Blu-ray Region Free Schwarzenegger"),
        ("Titanic", 1953, "Titanic Blu-ray 3D Collector's Edition James Cameron 2012 release"),
        ("Titanic", 1953, "Titanic Blu-ray 3D Box Set James Cameron"),
    ],
)
def test_a_wrong_product_no_rule_can_see_is_pushed_under_its_own_title(
    film_title: str, year: int, title: str
) -> None:
    film = _film(film_title, year)
    named = _named(film, title)
    if named is None:
        # Refused after all (another rule caught it): nothing is pushed under the film.
        return
    listing = ScanListing(
        listing=_listing(title, condition_id="4000"),
        legacy_id="1",
        listed_at=None,
        postage=Decimal("1.50"),
        image_url=None,
        buy_now=True,
    )
    find = Find(
        film, named[1], listing, DealFigure(Decimal("12.00"), 7, "used_quartile"), False, 46
    )
    alert = deal_alert(find, uuid.uuid4())
    assert alert.title == title
    assert alert.body.startswith("Very good, £6.50 with postage on eBay")
    assert f"Filed as {film_title} ({year})" in alert.body


# ---------------------------------------------------------------------------
# AG6 (MK53-01): the seven pushes of 23 Oct–16 Nov that named another film or product
# ---------------------------------------------------------------------------

#: The people the crafted titles name, as the app holds them: cast of some film it has. Each
#: of the five same-title films is told apart by someone in this list (25 Nov, read-only).
OTHER_CAST = [
    "Nash Edgerton",
    "Michael Dorman",
    "Benedict Hardie",
    "Sam Elliott",
    "James Franco",
    "Ewan McGregor",
    "Michelle Williams",
    "Hugh Jackman",
    "Ronald Pickup",
    "Tom Hanks",
    "Claude Rains",
]


def _cast(film_title: str, year: int, *people: str) -> CatalogueFilm:
    film = _film(film_title, year)
    return CatalogueFilm(
        **{**film.__dict__, "people": frozenset(name_key(person) for person in people)}
    )


def _named_with_cast(film: CatalogueFilm, title: str) -> tuple[CatalogueFilm, str] | None:
    catalogue = Catalogue(people=PeopleIndex.of(OTHER_CAST))
    catalogue.add(film)
    return catalogue.named_in(_listing(title))


# (filed under, its year, its own cast, a crafted title carrying the push's tell, the film it is)
OTHER_FILMS = [
    (
        "The Invisible Man",
        1933,
        ["Claude Rains"],
        "The Invisible Man 4K UHD Blu-ray Nash Edgerton Michael Dorman",
        "2020",
    ),
    ("Road House", 1948, [], "Road House 4K UHD Blu-ray Patrick Swayze Sam Elliott", "1989"),
    ("The Letter", 1940, [], "The Letter Blu-ray Italian import Winona Rider James Franco", "2012"),
    ("Deception", 1946, [], "Deception Blu-ray EWAN MCGREGOR Michelle Williams", "2008"),
    # Found by the rule's own measurement (25 Nov), not in the review's seven.
    ("The Time of Their Lives", 1946, [], "The Time of Their Lives Blu-ray Ronald Pickup", "2017"),
]


@pytest.mark.parametrize(("film_title", "year", "own", "title", "really"), OTHER_FILMS)
def test_a_listing_naming_another_films_cast_is_refused(
    film_title: str, year: int, own: list[str], title: str, really: str
) -> None:
    film = _cast(film_title, year, *own)
    assert _named_with_cast(film, title) is None, f"the {really} film"
    # The cast is the only tell: without the people the matcher passes it as the filed film.
    assert _named(film, title) is not None


def test_the_films_own_cast_and_unknown_names_are_the_film() -> None:
    phillips = _cast("Captain Phillips", 2013, "Tom Hanks")
    assert _named_with_cast(phillips, "Captain Phillips 4K UHD Tom Hanks") == (phillips, "4k_uhd")
    # Nobody the app holds a credit for: a seller's own words are never a person.
    rains = _cast("The Invisible Man", 1933, "Claude Rains")
    assert _named_with_cast(rains, "The Invisible Man Blu-ray Universal Classic Monsters") == (
        rains,
        "blu_ray",
    )
    # A name in the film's own title is the title, not cast ("Hugh Jackman" stands in).
    jackman = _cast("Hugh Jackman Live", 2020)
    assert _named_with_cast(jackman, "Hugh Jackman Live Blu-ray") == (jackman, "blu_ray")


def test_mastered_in_4k_is_sonys_blu_ray_line() -> None:
    """ "Captain Phillips (2013) Blu-ray Mastered in 4K" was pushed as a 4K, 67% under."""
    film = _film("Captain Phillips", 2013)
    title = "Captain Phillips (2013) Blu-ray Mastered in 4K Tom Hanks Region B"
    assert _named(film, title) == (film, "blu_ray")
    assert not match(_listing(title), film_title="Captain Phillips", format_code="4k_uhd").ok
    # "Remastered in 4K" was already the same rule.
    assert _named(film, "Captain Phillips Blu-ray Remastered in 4K") == (film, "blu_ray")


def test_one_cut_only_is_one_disc_of_a_set() -> None:
    """ "The Exorcist 4K Extended Director's Cut ONLY …" was pushed as 62% under the set."""
    film = _film("The Exorcist", 1973)
    assert (
        _named(film, "The Exorcist 4K Extended Director’s Cut ONLY, No Theatrical Copies") is None
    )
    # The cut itself, sold whole, is still the film.
    assert _named(film, "The Exorcist 4K UHD Extended Director's Cut") == (film, "4k_uhd")


def test_anastasia_is_the_one_the_rule_cannot_see() -> None:
    """Named only by its directors, whom the app holds as writers or not at all, Don Bluth's
    *Anastasia* still reads as the 1956 film: its push names the listing's own title."""
    film = _cast("Anastasia", 1956)
    assert _named_with_cast(film, "Anastasia Blu-ray Gary Goldman Don Bluth") is not None
