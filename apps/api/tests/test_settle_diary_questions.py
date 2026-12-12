"""AI5 (#407): the plain diary questions settled by rule, at the owner's word.

The rules (``diary_rules``) read TMDB, here a small made-up one; the settling script
(``settle_diary_questions``) plans and applies on Postgres, the films and lines made up too.
"""

import re
import uuid
from collections.abc import Callable
from datetime import date, datetime
from decimal import Decimal
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.admin_action import AdminAction
from src.models.assigned_review import AssignedReview
from src.models.movie import Movie
from src.models.profile import Profile
from src.models.watch_log import WatchLog
from src.scripts import settle_diary_questions as settling
from src.services import diary_questions as diary
from src.services import diary_rules as rules
from src.tmdb.models import Movie as TmdbMovie
from src.tmdb.models import SearchResult, SearchResults, TvSearchResult, TvSearchResults, TvShow
from tests.test_needs_you_api import api_session as api_session
from tests.test_needs_you_api import client_as as client_as
from tests.test_needs_you_api import people as people

#: tmdb id: title, release date, votes, director.
FILMS: dict[int, tuple[str, str, int, str]] = {
    3001: ("Quill", "2005-02-11", 3000, "Ada Lane"),
    3002: ("Old Pier", "2003-02-21", 2269, "Tam Pole"),
    3003: ("Old Pier", "2003-06-01", 0, "Jo White"),
    3004: ("Rooks", "2023-08-18", 1076, "Joss Green"),
    3005: ("The Rooks", "2023-02-22", 432, "Nat Marsh"),
    3006: ("Nights Of Frost", "2016-05-05", 3, "Dee Makin"),
    3007: ("(300) Nights of Frost", "2009-07-17", 11000, "Mae Wolfe"),
    3008: ("Carrow", "2013-10-18", 900, "Kim Peirce"),
    3009: ("Foil", "2013-05-05", 11, "Ira Holt"),
    3010: ("Foil", "2014-03-14", 6747, "Dan Villon"),
    3011: ("Ani Brook: Night Watch", "2023-01-01", 2, "Shan Bay"),
    3012: (
        "Night Watch - Last Light Part One",
        "2023-07-08",
        5592,
        "Kit Quarry",
    ),
    3013: ("Kinfolk", "1994-05-01", 5, "Elle Proud"),
    3014: ("Lark", "2010-05-01", 50, "Bo Reed"),
    3015: ("Lark", "2010-09-09", 40, "Cy Moss"),
    3016: ("Carrow", "1976-11-03", 5000, "Bram Dell"),
}
#: tmdb id: name, first air date, votes.
SERIES: dict[int, tuple[str, str, int]] = {
    4001: ("Kinfolk", "1994-09-22", 9693),
    4002: ("Lion Duke", "2020-03-20", 1200),
    4003: ("Odd Hours", "2016-07-15", 22284),
}


def _words(text: str) -> set[str]:
    return set(rules.same_title(text).split())


class FakeTmdb:
    """TMDB as the rules read it: a search finds every title holding all the query's words, a
    year keeps that year's, and the most voted come first."""

    async def get_movie(
        self, movie_id: int, append_to_response: list[str] | None = None, language: str = "en-US"
    ) -> TmdbMovie:
        title, released, votes, _director = FILMS[movie_id]
        return TmdbMovie(
            id=movie_id,
            title=title,
            original_title=title,
            overview="",
            release_date=released,
            vote_count=votes,
        )

    async def get_movie_full(self, movie_id: int, language: str = "en-US") -> TmdbMovie:
        title, released, votes, director = FILMS[movie_id]
        crew = [{"id": 1, "name": director, "job": "Director", "department": "Directing"}]
        return TmdbMovie.model_validate(
            {
                "id": movie_id,
                "title": title,
                "original_title": title,
                "overview": "",
                "release_date": released,
                "vote_count": votes,
                "credits": {"crew": [dict(member, credit_id="c1") for member in crew]},
            }
        )

    async def get_tv_full(self, tv_id: int, language: str = "en-US") -> TvShow:
        name, aired, votes = SERIES[tv_id]
        return TvShow(id=tv_id, name=name, first_air_date=aired, vote_count=votes)

    async def search_movie(
        self,
        query: str,
        year: int | None = None,
        page: int = 1,
        language: str = "en-US",
        include_adult: bool = False,
    ) -> SearchResults:
        hits = [
            SearchResult(
                id=tmdb_id,
                title=title,
                original_title=title,
                release_date=released,
                vote_count=votes,
            )
            for tmdb_id, (title, released, votes, _director) in FILMS.items()
            if _words(query) <= _words(title) and (year is None or released[:4] == str(year))
        ]
        return SearchResults(results=sorted(hits, key=lambda hit: -hit.vote_count))

    async def search_tv(
        self, query: str, page: int = 1, language: str = "en-US"
    ) -> TvSearchResults:
        hits = [
            TvSearchResult(id=tv_id, name=name, first_air_date=aired, vote_count=votes)
            for tv_id, (name, aired, votes) in SERIES.items()
            if _words(query) <= _words(name)
        ]
        return TvSearchResults(results=sorted(hits, key=lambda hit: -hit.vote_count))


def _offer(tmdb_id: int) -> dict[str, Any]:
    title, released, _votes, director = FILMS[tmdb_id]
    film = diary.Film(title, int(released[:4]), director, None, tmdb_id)
    return {"value": "film1", **diary.choice_fields(film)}


async def _decide(title: str, year: int | None, *offered: int) -> rules.Decision:
    return await rules.decide(FakeTmdb(), title, year, [_offer(tmdb_id) for tmdb_id in offered])


@pytest.mark.parametrize(
    ("title", "year", "offered", "rule", "picked"),
    [
        # One film of that title and year: the review offered it.
        ("Quill", 2005, (3001,), rules.ONLY, 3001),
        # Two of that title and year; Tam Pole's has 2,269 votes, the other none.
        ("Old Pier", 2003, (3002, 3003), rules.FAMOUS, 3002),
        # "The Rooks" is not "Rooks": a leading article counts.
        ("Rooks", 2023, (3004, 3005), rules.ONLY, 3004),
        # The question offered the wrong film; a search by the whole title finds the right one.
        ("(300) Nights of Frost", 2009, (3006,), rules.AFRESH, 3007),
        # The guard: an 11-vote film of 2013 is not Foil when Villon's, dated 2014, has
        # 6,747. Nothing of 2013 is plausible, so the famous one a year out is it.
        ("Foil", 2013, (3009,), rules.YEAR_OUT, 3010),
        # TMDB's title runs on from the diary's, the same year, far the most voted.
        ("Night Watch – Last Light", 2023, (3011,), rules.LONGER, 3012),
    ],
)
async def test_the_rules_settle_a_plain_line(
    title: str, year: int, offered: tuple[int, ...], rule: str, picked: int
) -> None:
    decision = await _decide(title, year, *offered)
    assert (decision.rule, decision.pick and decision.pick.tmdb_id) == (rule, picked)
    assert decision.why.split(" ")[1] == "votes"


@pytest.mark.parametrize(
    ("title", "year", "offered"),
    [
        # Two of that title and year, neither far ahead: 50 votes against 40.
        ("Lark", 2010, (3014, 3015)),
        # A series a year out is not taken: film or series is the person's to say.
        ("Kinfolk", 1993, (3013,)),
        ("Quill", None, (3001,)),
    ],
)
async def test_the_rules_leave_a_real_choice_to_its_person(
    title: str, year: int | None, offered: tuple[int, ...]
) -> None:
    decision = await _decide(title, year, *offered)
    assert (decision.rule, decision.pick, decision.settled) == (None, None, False)


async def test_a_series_is_offered_first_by_its_name_or_the_start_of_the_line() -> None:
    tmdb = FakeTmdb()
    kinfolk = await rules.series_first(tmdb, "Kinfolk")
    finale = await rules.series_first(tmdb, "Odd Hours 5: The Finale")
    assert (kinfolk and kinfolk.tmdb_tv_id, finale and finale.tmdb_tv_id) == (4001, 4003)
    assert await rules.series_first(tmdb, "Lark") is None


def test_offering_first_puts_the_film_first_and_names_each_by_its_place() -> None:
    choices = [
        {**_offer(3013), "value": "film1"},
        {**_offer(3010), "value": "film2"},
        {**_offer(3009), "value": "film3"},
        {"value": diary.NONE, "label": diary.NONE_LABEL},
    ]
    first = diary.choice_fields(diary.Film("Kinfolk", 1994, None, None, None, 4001))
    offered = diary.offering_first(choices, first)
    assert [
        (choice["value"], choice.get("tmdbTvId") or choice.get("tmdbId")) for choice in offered
    ] == [
        ("film1", 4001),
        ("film2", 3013),
        ("film3", 3010),
        ("none", None),
    ]
    again = diary.offering_first(offered, {**_offer(3010)})
    assert [choice.get("tmdbTvId") or choice.get("tmdbId") for choice in again] == [
        3010,
        4001,
        3013,
        None,
    ]


async def _row(
    db: AsyncSession,
    title: str,
    year: int,
    *,
    tmdb_id: int | None = None,
    tmdb_tv_id: int | None = None,
) -> Movie:
    movie = Movie(
        id=uuid.uuid4(),
        title=title,
        original_title=title,
        year=year,
        media_type="tv" if tmdb_tv_id else "film",
        tmdb_id=tmdb_id,
        tmdb_tv_id=tmdb_tv_id,
    )
    db.add(movie)
    await db.flush()
    return movie


def _film(tmdb_id: int) -> diary.Film:
    title, released, _votes, director = FILMS[tmdb_id]
    return diary.Film(title, int(released[:4]), director, None, tmdb_id)


async def _world(db: AsyncSession, people: dict[str, Profile]) -> dict[str, Any]:
    """Eight questions to settle, one to ask again and one to leave, Craig's and Mark's."""
    craig, mark = people["craig"].id, people["mark"].id
    duke = await _row(db, "Lion Duke", 2020, tmdb_tv_id=4002)
    wrong = await _row(db, "Carrow", 1976, tmdb_id=3016)
    watch = WatchLog(
        id=uuid.uuid4(),
        movie_id=wrong.id,
        user_id=craig,
        watched_at=date(2023, 4, 1),
        letterboxd_viewing_id="881006",
        tmdb_id=None,
    )
    db.add(watch)
    await db.flush()

    def line(viewing: str, title: str, year: int) -> diary.DiaryLine:
        return diary.DiaryLine(viewing, date(2024, 3, 3), title, year, Decimal("3.5"), True)

    duke_film = diary.Film("Lion Duke", 2020, None, duke.id, None, tmdb_tv_id=4002)
    questions = [
        diary.entry_question(craig, line("881001", "Quill", 2005), [_film(3001)]),
        diary.entry_question(craig, line("881002", "Old Pier", 2003), [_film(3002), _film(3003)]),
        diary.entry_question(craig, line("881003", "Rooks", 2023), [_film(3004), _film(3005)]),
        diary.entry_question(craig, line("881004", "(300) Nights of Frost", 2009), [_film(3006)]),
        diary.entry_question(craig, line("881005", "Lion Duke", 2020), [duke_film]),
        diary.correction_question(
            craig,
            watch.id,
            diary.DiaryLine("881006", date(2023, 4, 1), "Carrow", 2013, None, False),
            diary.Film("Carrow", 1976, "Bram Dell", wrong.id, 3016),
            [_film(3008)],
        ),
        diary.entry_question(craig, line("881007", "Kinfolk", 1993), [_film(3013)]),
        diary.entry_question(craig, line("881008", "Lark", 2010), [_film(3014), _film(3015)]),
        diary.entry_question(mark, line("881009", "Foil", 2013), [_film(3009)]),
        diary.entry_question(mark, line("881010", "Night Watch – Last Light", 2023), [_film(3011)]),
    ]
    seeded = await diary.seed(db, questions, people["craig"])
    assert seeded.written == 10
    return {"people": {"Craig": craig, "Mark": mark}, "watch": watch, "duke": duke}


APPROVED = ({"Craig": 6, "Mark": 2}, {"Craig": 1, "Mark": 0})


async def _question(db: AsyncSession, logged: str) -> AssignedReview:
    title = f"{logged} in your diary"
    row = await db.scalar(
        select(AssignedReview)
        .where(AssignedReview.wording["title"].astext == title)
        .execution_options(populate_existing=True)
    )
    assert row is not None
    return row


async def _watch(db: AsyncSession, viewing_id: str) -> WatchLog | None:
    found: WatchLog | None = await db.scalar(
        select(WatchLog)
        .where(WatchLog.letterboxd_viewing_id == viewing_id)
        .execution_options(populate_existing=True)
    )
    return found


async def _answered(db: AsyncSession) -> int:
    count = await db.scalar(
        select(func.count())
        .select_from(AssignedReview)
        .where(AssignedReview.kind.in_(diary.DIARY_KINDS), AssignedReview.answer.is_not(None))
    )
    return int(count or 0)


async def _film_row(db: AsyncSession, tmdb_id: int) -> Movie:
    movie = await db.scalar(select(Movie).where(Movie.tmdb_id == tmdb_id))
    assert movie is not None
    return movie


async def test_planning_settles_asks_again_and_leaves_and_applying_answers_as_a_tap(
    api_session: AsyncSession,
    people: dict[str, Profile],
    client_as: Callable[[str], AsyncClient],
) -> None:
    world = await _world(api_session, people)
    plan = await settling.plan_settling(api_session, FakeTmdb(), world["people"])

    rules_by_line = {(item["person"], item["logged"]): item["rule"] for item in plan.settle}
    assert rules_by_line == {
        ("Craig", "Quill (2005)"): rules.ONLY,
        ("Craig", "Old Pier (2003)"): rules.FAMOUS,
        ("Craig", "Rooks (2023)"): rules.ONLY,
        ("Craig", "(300) Nights of Frost (2009)"): rules.AFRESH,
        ("Craig", "Lion Duke (2020)"): rules.ONLY,
        ("Craig", "Carrow (2013)"): rules.ONLY,
        ("Mark", "Foil (2013)"): rules.YEAR_OUT,
        ("Mark", "Night Watch – Last Light (2023)"): rules.LONGER,
    }
    assert [(item["person"], item["logged"]) for item in plan.reask] == [
        ("Craig", "Kinfolk (1993)")
    ]
    assert [(item["person"], item["logged"]) for item in plan.left] == [("Craig", "Lark (2010)")]
    saved = plan.saved()
    digest = settling.plan_hash(saved)

    result = await settling.apply_plan(
        api_session, saved, digest, world["people"], people["craig"], None, APPROVED
    )
    assert (result.settled, result.reasked) == (8, 1)

    # An entry's watch, as its person's tap records it.
    quill = await _watch(api_session, "881001")
    assert quill is not None
    assert (quill.user_id, quill.movie_id, quill.tmdb_id) == (
        people["craig"].id,
        (await _film_row(api_session, 3001)).id,
        3001,
    )
    assert (quill.watched_at, quill.personal_rating, quill.is_rewatch) == (
        date(2024, 3, 3),
        Decimal("3.5"),
        True,
    )
    duke = await _watch(api_session, "881005")
    assert duke is not None and duke.movie_id == world["duke"].id
    pier = await _watch(api_session, "881002")
    assert pier is not None and pier.tmdb_id == 3002
    # A correction's watch moves.
    moved = await api_session.get(WatchLog, world["watch"].id, populate_existing=True)
    assert moved is not None
    assert (moved.movie_id, moved.tmdb_id) == ((await _film_row(api_session, 3008)).id, 3008)

    # A film the question did not offer is offered first, then answered.
    foil = await _question(api_session, "Foil (2013)")
    assert (foil.answer, foil.revision) == ("film1", 2)
    first = foil.wording["choices"][0]
    assert (first["tmdbId"], first["label"]) == (3010, "Foil (2014), Dan Villon")
    assert [choice["value"] for choice in foil.wording["choices"]] == ["film1", "film2", "none"]
    foil_watch = await _watch(api_session, "881009")
    assert foil_watch is not None
    assert (foil_watch.user_id, foil_watch.tmdb_id) == (people["mark"].id, 3010)
    frost = await _question(api_session, "(300) Nights of Frost (2009)")
    assert frost.wording["choices"][0]["tmdbId"] == 3007

    # Asked again with the series first, still open.
    kinfolk = await _question(api_session, "Kinfolk (1993)")
    assert (kinfolk.answer, kinfolk.revision) == (None, 2)
    assert [
        (choice.get("tmdbTvId"), choice.get("tmdbId")) for choice in kinfolk.wording["choices"]
    ] == [(4001, None), (None, 3013), (None, None)]
    assert kinfolk.wording["choices"][0]["label"] == "Kinfolk (1994), TV series"
    lark = await _question(api_session, "Lark (2010)")
    assert (lark.answer, lark.revision) == (None, 1)

    # Each is audited to the owner, with its rule and his word.
    audit = await api_session.scalar(
        select(AdminAction).where(
            AdminAction.target_id == str(foil.id), AdminAction.action_type == "update"
        )
    )
    assert audit is not None and audit.user_id == people["craig"].id
    assert (audit.changes["settledBy"], audit.changes["rule"], audit.changes["atWordOf"]) == (
        "rule",
        rules.YEAR_OUT,
        settling.WORD,
    )
    assert audit.changes["choices"]["to"][0]["tmdbId"] == 3010
    assert audit.changes["recorded"]["tmdbId"] == 3010

    # Mark's card reads settled, on the film the rule chose.
    card = (await client_as("mark").get(f"/api/v1/needs-you/reviews/{foil.id}")).json()
    assert (card["status"], card["canAnswer"], card["choices"][0]["label"]) == (
        "resolved",
        False,
        "Foil (2014), Dan Villon",
    )

    # A second run writes nothing: the plan's questions are answered now.
    with pytest.raises(SystemExit, match="not as the plan read it"):
        await settling.apply_plan(
            api_session, saved, digest, world["people"], people["craig"], None, APPROVED
        )
    assert await _answered(api_session) == 8


async def test_applying_stops_before_writing_unless_all_is_as_planned(
    api_session: AsyncSession, people: dict[str, Profile]
) -> None:
    world = await _world(api_session, people)
    saved = (await settling.plan_settling(api_session, FakeTmdb(), world["people"])).saved()
    digest = settling.plan_hash(saved)
    craig = people["craig"]
    watch_id = world["watch"].id

    with pytest.raises(SystemExit, match="hash"):
        await settling.apply_plan(
            api_session, saved, "0" * 64, world["people"], craig, None, APPROVED
        )
    with pytest.raises(SystemExit, match="not the approved"):
        await settling.apply_plan(api_session, saved, digest, world["people"], craig, None)

    # Its person tapped one since the plan read it.
    quill = await _question(api_session, "Quill (2005)")
    quill.revision += 1
    await api_session.flush()
    with pytest.raises(SystemExit, match=re.escape("Quill (2005) is not as the plan read it")):
        await settling.apply_plan(
            api_session, saved, digest, world["people"], craig, None, APPROVED
        )
    assert await _answered(api_session) == 0
    assert await _watch(api_session, "881002") is None
    quill.revision -= 1
    await api_session.flush()

    # A tap's own check refuses the last one settled (its film is in the Trash): every one
    # written before it rolls back with it.
    last = saved["settle"][-1]
    if last["choices"] is not None:
        choices = last["choices"]
    else:
        question = await api_session.get(AssignedReview, uuid.UUID(last["questionId"]))
        assert question is not None and question.wording is not None
        choices = question.wording["choices"]
    chosen = next(choice for choice in choices if choice["value"] == last["answer"])
    if chosen.get("movieId") is not None:
        # Lion Duke, the one the catalogue holds: trash the one before it instead.
        last = saved["settle"][-2]
        question = await api_session.get(AssignedReview, uuid.UUID(last["questionId"]))
        assert question is not None and question.wording is not None
        choices = last["choices"] or question.wording["choices"]
        chosen = next(choice for choice in choices if choice["value"] == last["answer"])
    trashed = await _row(api_session, chosen["title"], chosen["year"], tmdb_id=chosen["tmdbId"])
    trashed.deleted_at = datetime(2026, 12, 1)
    await api_session.commit()
    with pytest.raises(SystemExit, match="Trash.*Nothing was written"):
        await settling.apply_plan(
            api_session, saved, digest, world["people"], craig, None, APPROVED
        )
    assert await _answered(api_session) == 0
    for viewing in ("881001", "881002", "881003", "881004", "881005", "881009", "881010"):
        assert await _watch(api_session, viewing) is None
    carrow = await api_session.get(WatchLog, watch_id, populate_existing=True)
    assert carrow is not None and carrow.tmdb_id is None
