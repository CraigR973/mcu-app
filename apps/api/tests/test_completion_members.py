"""What counts as a member of a completion set — roadmap §11.1.

Split out from ``test_completion_sets.py`` because none of it needs a database: these are
assertions about which of TMDB's answers become members, which is where a wrong
denominator would come from. A set that reported "12 of 91" where the truth is "12 of 54"
would look entirely plausible, so every filter is pinned here rather than left to the
service's docstring.
"""

from __future__ import annotations

import pytest

from src.services.completion import RULES, WHY, as_self_or_archive, select_films, select_members
from src.tmdb.models import PersonMovieCredit, PersonMovieCredits

#: Hitchcock's real TMDB person id, as it appears in this collection's own credits.
HITCHCOCK = 2636


def _credit(
    tmdb_id: int,
    title: str,
    *,
    year: str | None = "1958",
    job: str | None = None,
    order: int | None = None,
    votes: int | None = 100,
    character: str | None = None,
) -> PersonMovieCredit:
    return PersonMovieCredit(
        id=tmdb_id,
        title=title,
        release_date=year,
        poster_path=f"/{tmdb_id}.jpg",
        vote_count=votes,
        job=job,
        order=order,
        character=character,
    )


def test_a_compilation_is_not_a_film_in_the_set() -> None:
    """Batch X12c (CT46-07): *Cinema 16: British Short Films* is among Nolan's directing
    credits on TMDB, flagged `video`."""
    credits = PersonMovieCredits(
        id=525,
        crew=[
            PersonMovieCredit(
                id=1, title="Memento", release_date="2000-10-11", vote_count=900, job="Director"
            ),
            PersonMovieCredit(
                id=2,
                title="Cinema16: British Short Films",
                release_date="2003-05-05",
                vote_count=7,
                job="Director",
                video=True,
            ),
        ],
    )
    assert [m.title for m in select_members(credits, "director")] == ["Memento"]


def test_a_short_is_not_a_film_in_the_set() -> None:
    """The credit list carries no runtime, so the shorts come from discover (40 minutes or
    less) and are left out by id."""
    credits = PersonMovieCredits(
        id=525,
        crew=[
            _credit(1, "Following", job="Director"),
            _credit(2, "Doodlebug", job="Director"),
            _credit(3, "Quay", job="Director"),
        ],
    )
    members = select_members(credits, "director", short_ids=frozenset({2, 3}))
    assert [m.title for m in members] == ["Following"]


def test_an_actors_set_counts_the_top_ten_billed_only() -> None:
    """Order counts from 0: the tenth billed is order 9, the eleventh is out."""
    credits = PersonMovieCredits(
        id=HITCHCOCK,
        cast=[
            _credit(1, "Tenth Billed", order=9),
            _credit(2, "Eleventh Billed", order=10),
            _credit(3, "Fifteenth Billed", order=14),
        ],
    )
    assert [m.title for m in select_members(credits, "actor")] == ["Tenth Billed"]


def test_a_directors_set_holds_only_what_he_directed() -> None:
    """TMDB returns a director's producing and writing credits in the same array.

    "The Hitchcock films" means the ones he directed. Counting the rest would report
    "12 of 91" where the truth is "12 of 54" — a plausible-looking wrong number, which is
    the failure mode this whole batch has to avoid.
    """
    credits = PersonMovieCredits(
        id=HITCHCOCK,
        crew=[
            _credit(1, "Vertigo", job="Director"),
            _credit(2, "Psycho", job="Director"),
            _credit(3, "A Film He Only Produced", job="Producer"),
            _credit(4, "A Film He Only Wrote", job="Writer"),
        ],
    )
    # A set, not a list: these two share a year, so the documented ordering (year, then
    # title) puts Psycho first. What is under test here is *membership*; the ordering has
    # its own test below.
    assert {m.title for m in select_members(credits, "director")} == {"Vertigo", "Psycho"}


def test_a_person_credited_twice_on_one_film_is_counted_once() -> None:
    """TMDB lists a person once per job, so a writer-director appears twice."""
    credits = PersonMovieCredits(
        id=HITCHCOCK,
        crew=[
            _credit(1, "Rope", job="Director"),
            _credit(1, "Rope", job="Producer"),
            _credit(1, "Rope", job="Director"),
        ],
    )
    assert [m.id for m in select_members(credits, "director")] == [1]


def test_an_unreleased_film_is_not_a_missing_film() -> None:
    """A credit with no release date has not come out.

    Counting it as missing makes every set permanently incomplete by construction — the
    denominator grows every time a project is announced, and the bar never reaches 100%.
    """
    credits = PersonMovieCredits(
        id=HITCHCOCK,
        crew=[
            _credit(1, "Released", job="Director"),
            _credit(2, "Announced Only", year=None, job="Director"),
            _credit(3, "Empty Date", year="", job="Director"),
        ],
    )
    assert [m.title for m in select_members(credits, "director")] == ["Released"]


def test_a_credit_with_no_votes_is_treated_as_a_phantom() -> None:
    credits = PersonMovieCredits(
        id=HITCHCOCK,
        crew=[
            _credit(1, "A Real Film", job="Director"),
            _credit(2, "A Fragment TMDB Has Not Cleaned Up", job="Director", votes=0),
        ],
    )
    assert [m.title for m in select_members(credits, "director")] == ["A Real Film"]


def test_an_actors_set_stops_at_billed_roles() -> None:
    """An actor's set is films they were *in*, not every crowd scene."""
    credits = PersonMovieCredits(
        id=HITCHCOCK,
        cast=[
            _credit(1, "A Leading Role", order=0),
            _credit(2, "A Supporting Role", order=8),
            _credit(3, "A Walk-On", order=40),
            _credit(4, "Unbilled", order=None),
        ],
    )
    assert [m.title for m in select_members(credits, "actor")] == [
        "A Leading Role",
        "A Supporting Role",
    ]


def test_an_actor_as_themselves_or_in_archive_footage_is_not_a_film_in_their_set() -> None:
    """AR2 (#450): the dry run on 24 Dec found 233 such missing films and no owned one, among them
    *Kurosawa's Way* (Eastwood as Self) and *Public Enemies: The Golden Age of the Gangster Film*
    (Bogart in archive footage). A real role stays, whatever it is called."""
    credits = PersonMovieCredits(
        id=HITCHCOCK,
        cast=[
            _credit(1, "Kurosawa's Way", order=2, character="Self"),
            _credit(2, "A Tribute", order=0, character="Himself"),
            _credit(3, "Her Story", order=1, character="Herself - Host"),
            _credit(4, "Public Enemies", order=3, character="Self (archive footage)"),
            _credit(5, "A Compilation", order=4, character="Rick Blaine (archive footage)"),
            _credit(6, "The Band", order=5, character="Themselves"),
            _credit(7, "Casablanca", order=0, character="Rick Blaine"),
            _credit(8, "Shop Floor", order=1, character="Mr. Selfridge"),
            _credit(9, "Uncredited Part", order=2, character=None),
            _credit(10, "Inside Job", order=0, character="Narrator (voice)"),
        ],
    )
    assert [m.title for m in select_members(credits, "actor")] == [
        "Casablanca",
        "Inside Job",
        "Shop Floor",
        "Uncredited Part",
    ]


def test_a_directors_documentary_stays_in_their_set() -> None:
    """AR2 (#450): the rule is the actor's credit only. Capra's *Why We Fight* films, which he
    directed, stay; a director's crew credit has no character to read."""
    credits = PersonMovieCredits(
        id=HITCHCOCK,
        crew=[_credit(1, "Why We Fight: Prelude to War", job="Director", character="Self")],
    )
    members = select_members(credits, "director")
    assert [m.title for m in members] == ["Why We Fight: Prelude to War"]


def test_members_are_ordered_oldest_first() -> None:
    credits = PersonMovieCredits(
        id=HITCHCOCK,
        crew=[
            _credit(1, "Later", year="1960", job="Director"),
            _credit(2, "Earlier", year="1940", job="Director"),
        ],
    )
    assert [m.title for m in select_members(credits, "director")] == ["Earlier", "Later"]


# ---------------------------------------------------------------------------
# AS8 (CT60-05): "as themselves" is a whole part of the credit
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "character",
    [
        "Self",
        "self",
        "Himself",
        "Herself (archive footage)",
        "Self - Narrator",
        "Self – Host",
        "Self- Interviewee",
        "Self (voice)",
        "Self (uncredited)",
        "Musician - Himself",
        "Billy Bush (Self)",
        "Himself / Charlie McCarthy",
        "Himself/1WLarry (voice)",
        "Self, Host",
        "Self. Special Agent. FBI",
        "Themselves",
        "Interviewee",
        "Presenter",
        "Myself",
        "Jesse James (archival)",
        "Rick Blaine (archive footage)",
        "Rick Blaine (archival footage)",
        "Self (archival footage)",
    ],
)
def test_a_credit_as_themselves_leaves_the_set(character: str) -> None:
    assert as_self_or_archive(character)


@pytest.mark.parametrize(
    "character",
    [
        "Mr. Selfridge",
        "Narrator",
        "Host",
        "Self-Made Man",
        "Older Self",
        "Future Self",
        "Self-Destruct Voice",
        "The Man Himself",
        "TV Presenter",
        "Celebration Montage Interviewee",
        "The Archivist",
        "Archival Clerk's Son",
        "",
        None,
    ],
)
def test_a_part_that_only_holds_the_word_stays(character: str | None) -> None:
    assert not as_self_or_archive(character)


# ---------------------------------------------------------------------------
# AS8 (CT60-01): each film left out has its reason
# ---------------------------------------------------------------------------


def test_every_rule_says_why_it_left_a_film_out() -> None:
    directing = PersonMovieCredits(
        id=HITCHCOCK,
        crew=[
            _credit(1, "Vertigo", job="Director"),
            _credit(2, "Only Produced", job="Producer"),
            _credit(3, "Undated", job="Director", year=None),
            _credit(4, "Unrated", job="Director", votes=0),
            _credit(5, "A Short", job="Director"),
            PersonMovieCredit(
                id=6,
                title="A Compilation",
                release_date="2003-05-05",
                vote_count=7,
                job="Director",
                video=True,
            ),
        ],
    )
    found = select_films(directing, "director", short_ids=frozenset({5}))
    assert [m.id for m in found.members] == [1]
    assert {i: why for i, (_, why) in found.dropped.items()} == {
        2: "job",
        3: "undated",
        4: "unvoted",
        5: "short",
        6: "video",
    }

    acting = PersonMovieCredits(
        id=4110,
        cast=[
            _credit(1, "The Big Sleep", order=0, character="Philip Marlowe"),
            _credit(2, "Way Down", order=30, character="Man in Bar"),
            _credit(3, "A Documentary", order=0, character="Self"),
        ],
    )
    found = select_films(acting, "actor")
    assert [m.id for m in found.members] == [1]
    assert {i: why for i, (_, why) in found.dropped.items()} == {2: "billing", 3: "self"}
    assert set(WHY) == set(RULES)


@pytest.mark.parametrize("order", [1, -1])
def test_a_film_credited_twice_is_a_member_if_either_credit_is_and_else_has_one_reason(
    order: int,
) -> None:
    """The reason is the rule that decided it: as its director nobody has rated it, which says
    more than that he also produced it."""
    crew = [
        _credit(1, "Rope", job="Producer"),
        _credit(1, "Rope", job="Director"),
        _credit(2, "A Lost Film", job="Writer", votes=0),
        _credit(2, "A Lost Film", job="Director", votes=0),
        _credit(2, "A Lost Film", job="Producer", votes=0),
    ][::order]
    found = select_films(PersonMovieCredits(id=HITCHCOCK, crew=crew), "director")
    assert [m.id for m in found.members] == [1]
    assert {i: why for i, (_, why) in found.dropped.items()} == {2: "unvoted"}
