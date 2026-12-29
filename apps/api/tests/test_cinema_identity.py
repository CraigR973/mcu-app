"""AC3 (#335): identity and run, case by case — the regression list in the ledger."""

from datetime import date, timedelta

import pytest

from src.services.cinemas.identity import (
    NO_FILM,
    Candidate,
    Facts,
    classify,
    formats_said,
    identify,
    read_title,
)

SHOWN = date(2026, 11, 5)


def film(
    tmdb_id: int,
    title: str,
    released: str | None,
    *uk: str,
    directors=(),
    runtime=None,
    original=None,
    imdb=None,
    votes=0,
):
    return Candidate(
        tmdb_id=tmdb_id,
        title=title,
        original_title=original or title,
        release_date=date.fromisoformat(released) if released else None,
        uk_cinema=tuple(sorted(date.fromisoformat(d) for d in uk)),
        directors=tuple(directors),
        runtime=runtime,
        imdb_id=imdb,
        vote_count=votes,
    )


def test_a_current_release_links_on_its_uk_date_and_is_a_first_run():
    clayface = film(
        1400940, "Clayface", "2026-10-19", "2026-10-23", directors=["James Watkins"], runtime=109
    )
    decision = identify(read_title("Clayface", SHOWN), Facts(), [clayface], SHOWN)
    assert decision.outcome == "linked"
    assert decision.corroboration == ("a UK cinema release on 2026-10-23, matching the programme",)
    assert classify(clayface.first_uk_release, SHOWN, read_title("Clayface", SHOWN)) == (
        "newRelease",
        "UK release 23 Oct 2026 · first run",
    )


def test_remakes_sharing_a_title_need_a_fact_to_tell_them_apart():
    original = film(1, "Resident Evil", "2002-03-15", "2002-07-12")
    remake = film(2, "Resident Evil", "2026-09-18", "2026-09-18")
    # Nothing but the title, and only the remake is in cinemas now: the programme decides.
    plain = identify(read_title("Resident Evil", SHOWN), Facts(), [original, remake], SHOWN)
    assert plain.outcome == "linked" and plain.candidate == remake
    # A rerun label rules out "in cinemas now"; with no other fact, Craig decides.
    rerun = identify(
        read_title("Resident Evil (4K Restoration)", SHOWN), Facts(), [original, remake], SHOWN
    )
    assert (
        rerun.outcome == "review" and rerun.reason == "the title matches, but nothing else agrees"
    )
    # The cinema's own year settles it.
    dated = identify(
        read_title("Resident Evil (4K Restoration)", SHOWN),
        Facts(year=2002),
        [original, remake],
        SHOWN,
    )
    assert dated.outcome == "linked" and dated.candidate == original


def test_two_corroborated_films_go_to_review_not_a_guess():
    a = film(1, "Wicker", "2026-10-30", "2026-10-30")
    b = film(2, "Wicker", "2026-10-02", "2026-10-02")
    decision = identify(read_title("Wicker", SHOWN), Facts(), [a, b], SHOWN)
    assert decision.outcome == "review" and decision.reason == "more than one film matches"
    assert set(decision.others) == {1, 2}


def test_foreign_and_alternative_titles_match_on_the_original_title():
    candidate = film(
        3,
        "Raise the Red Lantern",
        "1991-09-10",
        "1992-03-27",
        original="大红灯笼高高挂",
        directors=["Zhang Yimou"],
    )
    decision = identify(
        read_title("Raise the Red Lantern", SHOWN),
        Facts(director="Zhang Yimou"),
        [candidate],
        SHOWN,
    )
    assert decision.outcome == "linked" and decision.corroboration == ("the director",)
    original = identify(
        read_title("大红灯笼高高挂", SHOWN), Facts(director="Zhang Yimou"), [candidate], SHOWN
    )
    assert original.outcome == "linked"


def test_an_anniversary_label_dates_the_film_and_makes_a_rerun():
    rocky = film(1366, "Rocky", "1976-11-21", "1977-03-31")
    remake = film(9, "Rocky", "2025-08-01")
    title = read_title("Throwback: Rocky (50th Anniversary)", SHOWN)
    decision = identify(title, Facts(), [rocky, remake], SHOWN)
    assert decision.outcome == "linked" and decision.candidate == rocky
    assert decision.corroboration == ("the anniversary's year 1976",)
    assert classify(rocky.first_uk_release, SHOWN, title) == (
        "olderFilm",
        "UK release 1977 · the cinema calls it an anniversary showing · rerun",
    )


def test_a_preview_before_uk_release_is_a_first_run():
    fjord = film(7, "Fjord", "2026-11-14", "2026-11-14")
    title = read_title("Fjord Unlimited Screening", SHOWN)
    assert title.query == "Fjord" and title.preview
    assert identify(title, Facts(), [fjord], SHOWN).outcome == "linked"
    assert classify(fjord.first_uk_release, SHOWN, title) == (
        "newRelease",
        "UK release 14 Nov 2026 · preview",
    )


def test_four_to_twelve_months_after_release_stays_unclassified():
    shown = date(2026, 11, 5)
    for months in (4, 8, 11):
        released = shown - timedelta(days=30 * months + 5)
        category, reason = classify(released, shown, read_title("A Film", shown))
        assert category == "unclassified", months
        assert reason.endswith("between first run and rerun")
    assert (
        classify(shown - timedelta(weeks=16), shown, read_title("A Film", shown))[0] == "newRelease"
    )
    assert (
        classify(shown - timedelta(days=365), shown, read_title("A Film", shown))[0] == "olderFilm"
    )


def test_events_and_double_bills_never_link():
    for title in (
        "National Theatre Live: Golden Boy",
        "RBO Cinema Season 2026-27: Carmen",
        "Rammstein – Live in Mexico City",
        "Stray Kids World Tour <RUN IT> LIVE VIEWING",
        "Heated Rivalry: Season 01 - Epi 01 & 02",
        "GFF Animated Wednesdays x Manipulate Arts: Horror Shorts",
        "We're Going on a Bear Hunt + The Tiger Who Came to Tea",
    ):
        read = read_title(title, SHOWN)
        assert (
            identify(read, Facts(), [film(1, title, "2026-01-01", "2026-11-01")], SHOWN).outcome
            == "event"
        ), title
    # A discussion after a film is still the film.
    assert read_title("Thorntree + discussion", SHOWN).query == "Thorntree"


def test_a_wrong_year_from_a_source_does_not_corroborate():
    clayface = film(1400940, "Clayface", "2026-10-19", "2026-10-23")
    # The year is wrong, but the UK release still matches the programme on its own.
    decision = identify(read_title("Clayface", SHOWN), Facts(year=1999), [clayface], SHOWN)
    assert "the cinema's year 1999" not in decision.corroboration
    # With a rerun label the programme cannot speak, and the wrong year cannot either.
    labelled = identify(
        read_title("Clayface (Restored)", SHOWN), Facts(year=1999), [clayface], SHOWN
    )
    assert labelled.outcome == "review"


def test_a_source_id_that_disagrees_with_the_title_goes_to_review():
    named = film(55, "Something Else Entirely", "2026-10-01", "2026-10-01")
    decision = identify(read_title("Primetime", SHOWN), Facts(tmdb_id=55), [named], SHOWN)
    assert decision.outcome == "review"
    assert decision.reason == "the cinema's own id names a film with another title"
    agrees = identify(
        read_title("Primetime", SHOWN),
        Facts(tmdb_id=56),
        [film(56, "Primetime", "2026-10-30", "2026-10-30")],
        SHOWN,
    )
    assert agrees.outcome == "linked" and agrees.corroboration == ("the cinema's own id",)


def test_no_uk_cinema_date_stays_unclassified():
    assert classify(None, SHOWN, read_title("A Film", SHOWN)) == (
        "unclassified",
        "no UK cinema release on record",
    )


def test_a_film_named_like_a_label_is_not_a_reissue():
    for title in ("The Restoration", "Reissued Film", "Throwback Thursday", "4K Lives"):
        read = read_title(title, SHOWN)
        assert read.query == title and read.rerun_label is None, title
    labelled = read_title("Reissued Film (4K Restoration)", SHOWN)
    assert labelled.query == "Reissued Film" and labelled.rerun_label == "4k"
    assert read_title("Members' Preview: Fjord", SHOWN).preview
    assert not read_title("The Preview Night", SHOWN).preview


def test_craigs_famous_classic_rule_links_a_lone_famous_film_of_its_title():
    """#339: one film of the title with 1,000+ TMDB votes, and every other under 100, agrees, so
    an unlabelled Elf in November is the 2003 film, and a rerun."""
    elf = film(10719, "Elf", "2003-10-09", "2003-12-05", votes=4757)
    namesake = film(99, "Elf", "2019-01-01", votes=12)
    title = read_title("Elf", SHOWN)
    decision = identify(title, Facts(), [elf, namesake], SHOWN)
    assert decision.outcome == "linked" and decision.candidate == elf
    assert decision.corroboration == ("the only famous film of this title (4,757 TMDB votes)",)
    assert classify(elf.first_uk_release, SHOWN, title) == ("olderFilm", "UK release 2003 · rerun")
    assert identify(title, Facts(), [elf], SHOWN).outcome == "linked"


def test_the_famous_rule_never_outvotes_a_known_namesake_or_one_in_cinemas_now():
    elf = film(10719, "Elf", "2003-10-09", "2003-12-05", votes=4757)
    title = read_title("Elf", SHOWN)
    obscure = film(99, "Elf", "2019-01-01", votes=12)
    for others, unread in [
        ([film(99, "Elf", "2019-01-01", votes=100)], 0),  # another film of the title is known
        ([obscure, film(98, "Elf", "1950-01-01", votes=1200)], 0),  # two famous films
        ([obscure], 100),  # an exact match the lookup found but did not read is known
    ]:
        decision = identify(title, Facts(), [elf, *others], SHOWN, unread_votes=unread)
        assert decision.outcome == "review"
    not_famous = film(10719, "Elf", "2003-10-09", "2003-12-05", votes=999)
    assert identify(title, Facts(), [not_famous, obscure], SHOWN).outcome == "review"
    # A namesake in UK cinemas now passes on its own: two pass, so Craig decides.
    current = film(99, "Elf", "2026-10-30", "2026-10-30", votes=12)
    assert identify(title, Facts(), [elf, current], SHOWN).reason == "more than one film matches"


def test_the_risk_craig_accepted_with_the_famous_rule():
    """#339: a new namesake TMDB has no UK cinema date for cannot pass beside a famous film of
    its title, so the famous film links, and is called a rerun. Craig took this on 5 Nov."""
    elf = film(10719, "Elf", "2003-10-09", "2003-12-05", votes=4757)
    new = film(99, "Elf", "2026-10-20", votes=3)
    decision = identify(read_title("Elf", SHOWN), Facts(), [elf, new], SHOWN)
    assert decision.outcome == "linked" and decision.candidate == elf


def test_the_three_titles_from_8_nov_read_as_the_films_and_event_they_are():
    """AE4 (#355, point 7): three real listings that went unmatched on 8 Nov."""
    access = read_title("Access Film Club: The Grand Budapest Hotel", SHOWN)
    assert access.query == "The Grand Budapest Hotel" and access.event is None

    arthur = read_title("Arthur Christmas (15th Anniversary).", SHOWN)
    assert arthur.query == "Arthur Christmas"
    assert arthur.rerun_label == "anniversary" and arthur.anniversary_year == SHOWN.year - 15

    panto = read_title("CBeebies Panto 2026: Treasure Island", SHOWN)
    assert panto.event is not None and panto.double_bill is False


def test_a_title_that_ends_in_its_own_full_stop_keeps_it():
    """Only a full stop after a decoration's bracket goes: "Monsters, Inc." is the film's own."""
    assert read_title("Monsters, Inc.", SHOWN).query == "Monsters, Inc."


# ---------------------------------------------------------------------------
# AS9 (CT60-02): the three listings of late December that sat apart from their film
# ---------------------------------------------------------------------------

XMAS = date(2026, 12, 28)


@pytest.mark.parametrize(
    ("listed", "query", "imax"),
    [
        ("Dune: Part Three - The IMAX Experience", "Dune: Part Three", True),
        ("The Odyssey: The IMAX Experience", "The Odyssey", True),
        ("Dune: Part Three (IMAX)", "Dune: Part Three", True),
        ("Dune: Part Three (IMAX 3D)", "Dune: Part Three", True),
        ("(IMAX) Interstellar", "Interstellar", True),
        ("Disney's Hexed", "Hexed", False),
        ("Disney\u2019s Hexed", "Hexed", False),
        ("Walt Disney's Bambi", "Bambi", False),
        ("Disney Pixar's Coco", "Coco", False),
        ("Disney and Pixar's Coco", "Coco", False),
        ("Pixar's Coco", "Coco", False),
        ("Marvel Studios' Avengers: Doomsday", "Avengers: Doomsday", False),
        ("DreamWorks Animation's Shrek", "Shrek", False),
        ("Toddler Club: Disney's Hexed (IMAX)", "Hexed", True),
    ],
)
def test_a_format_and_a_studios_name_are_not_the_films(listed, query, imax):
    title = read_title(listed, XMAS)
    assert title.query == query and title.imax is imax and title.event is None


@pytest.mark.parametrize(
    "own",
    [
        # A person's name is part of the film's, and tells it from its namesakes.
        "Tyler Perry's Joe's College Road Trip",
        "Bram Stoker's Dracula",
        "National Lampoon's Christmas Vacation",
        "Pan's Labyrinth",
        "The Bishop's Wife",
        # A studio's name that is not a possessive, and one alone.
        "Disney",
        "Pixar's",
        "The Pixar Story",
        # #470: "Preview" and "Caption" in a film's own name.
        "Preview",
        "Sneak Preview",
        "The Preview Murder Mystery",
        "Preview Murder Mystery",
        "The Preview: Part Two",
        "Caption",
        "The Last Caption",
        "Closed Captions",
        "Open Caption",
        "The Open Caption",
        # A decoration starts a word: "Climax" used to be searched as "Cl".
        "Climax",
        "Unrestored",
        "IMAX",
    ],
)
def test_a_films_own_words_stay(own):
    title = read_title(own, XMAS)
    assert title.query == own and title.whole is None and title.names == (own,)


def test_the_two_listings_link_to_their_film_and_say_imax():
    dune = film(1170608, "Dune: Part Three", "2026-12-16", "2026-12-18")
    imax = read_title("Dune: Part Three - The IMAX Experience", XMAS)
    assert identify(imax, Facts(), [dune], XMAS).candidate == dune
    hexed = film(1538497, "Hexed", "2026-11-25", "2026-11-27")
    listing = read_title("Disney's Hexed", XMAS)
    assert identify(listing, Facts(), [hexed], XMAS).candidate == hexed
    # Once the listing is its film its title is not read, so the showing itself says IMAX.
    assert formats_said((), imax) == ["IMAX"]
    assert formats_said(("Format.Projection.Imax",), imax) == ["Format.Projection.Imax"]
    assert formats_said(("3D",), imax) == ["3D", "IMAX"]
    assert formats_said((), listing) == [] and formats_said(("2D",), listing) == ["2D"]


# ---------------------------------------------------------------------------
# #470: two labels the rules did not know, each on a listing that found no film
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("listed", "query", "preview", "imax", "captions"),
    [
        ("Preview: The History of Concrete", "The History of Concrete", True, False, False),
        ("Members' Preview: Club Kid", "Club Kid", True, False, False),
        ("(IMAX) Preview: Dune: Part Three", "Dune: Part Three", True, True, False),
        (
            "Dune: Part Three - IMAX 2D (12A) - Open Caption",
            "Dune: Part Three",
            False,
            True,
            True,
        ),
        (
            "Dune: Part Three - IMAX 2D (12A) - Open Captioned",
            "Dune: Part Three",
            False,
            True,
            True,
        ),
        (
            "Dune: Part Three - IMAX 2D (12A) - Open Captions",
            "Dune: Part Three",
            False,
            True,
            True,
        ),
        ("Dune: Part Three \u2013 Open-Captioned", "Dune: Part Three", False, False, True),
        ("Dune: Part Three (Open Captions) (IMAX)", "Dune: Part Three", False, True, True),
    ],
)
def test_a_preview_and_open_captions_are_not_the_films(listed, query, preview, imax, captions):
    title = read_title(listed, XMAS)
    assert (title.query, title.preview, title.imax, title.captions) == (
        query,
        preview,
        imax,
        captions,
    )
    # Neither is ever a film's own words, so the title as listed is not asked first.
    assert title.names == (query,) and title.event is None and not title.strand


def test_the_two_listings_of_december_link_to_their_film():
    concrete = film(904, "The History of Concrete", "2026-01-22")
    listing = read_title("Preview: The History of Concrete", XMAS)
    assert identify(listing, Facts(), [concrete], XMAS).candidate == concrete
    dune = film(1170608, "Dune: Part Three", "2026-12-16", "2026-12-18")
    captioned = read_title("Dune: Part Three - IMAX 2D (12A) - Open Caption", XMAS)
    assert identify(captioned, Facts(), [dune], XMAS).candidate == dune
    # Its title is not read once it is the film's, so the showing itself says it has captions.
    assert formats_said(("IMAX",), captioned) == ["IMAX", "Open captions"]
    assert formats_said((), captioned) == ["IMAX", "Open captions"]
    assert formats_said(("IMAX", "Open Caption"), captioned) == ["IMAX", "Open Caption"]
    assert formats_said((), listing) == []


def test_a_film_really_called_that_is_found_first():
    """TMDB has "Disney's The Kid" and "The Kid": the title as listed is asked first."""
    title = read_title("Disney's The Kid (4K)", XMAS)
    assert title.names == ("Disney's The Kid", "The Kid") and title.rerun_label == "4k"
    disneys = film(10428, "Disney's The Kid", "2000-07-07", "2000-11-03", votes=1200)
    chaplins = film(10098, "The Kid", "1921-01-21", "1921-02-06", votes=2200)
    assert identify(title, Facts(), [chaplins, disneys], XMAS).candidate == disneys
    # With no film of the whole name, the cleaned one is asked.
    assert identify(title, Facts(), [chaplins], XMAS).candidate == chaplins
    documentary = read_title("Space Station: The IMAX Experience", XMAS)
    assert documentary.names == ("Space Station: The IMAX Experience", "Space Station")
    # "(IMAX)" is never a film's own words.
    assert read_title("Dune: Part Three (IMAX)", XMAS).names == ("Dune: Part Three",)


def test_a_source_id_for_a_studios_film_is_not_a_conflict():
    kid = film(10428, "The Kid", "2000-07-07", "2000-11-03")
    decision = identify(read_title("Disney's The Kid", XMAS), Facts(tmdb_id=10428), [kid], XMAS)
    assert decision.outcome == "linked"


def test_no_film_of_the_title_says_so_in_the_words_the_join_reads():
    decision = identify(read_title("ZERO A.D.", XMAS), Facts(), [], XMAS)
    assert decision.outcome == "unlinked" and decision.reason == NO_FILM


@pytest.mark.parametrize(
    ("listed", "strand"),
    [
        ("Toddler Club: Frozen", True),
        ("Throwback: Rocky", True),
        ("(IMAX) Toddler Club: Frozen", True),
        ("Members' Preview: Frozen", False),
        ("(IMAX) Frozen", False),
        ("Frozen", False),
    ],
)
def test_a_cinemas_strand_is_told_from_a_preview_and_a_format(listed, strand):
    assert read_title(listed, XMAS).strand is strand
