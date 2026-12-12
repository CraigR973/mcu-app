"""AI3 (#406): planning and applying the diary questions, from a made-up export.

The real export is personal and stays on the Mac (#161); these files have its shape only.
"""

import csv
import json
import uuid
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.assigned_review import AssignedReview
from src.models.movie import Movie, MovieCredit
from src.models.profile import Profile
from src.models.watch_log import WatchLog
from src.scripts import seed_diary_questions as seeding
from src.services import diary_questions as diary
from src.tmdb.models import Movie as TmdbMovie
from src.tmdb.models import SearchResult, SearchResults, TvSearchResult, TvSearchResults
from tests.test_needs_you_api import api_session as api_session
from tests.test_needs_you_api import people as people

TV = "TMDB lists '{title}' as a TV series ({year}), and has no film of exactly that name."


class FakeTmdb:
    """TMDB as planning reads it: films with their director, searches by title and year."""

    def __init__(self) -> None:
        self.films = {
            990402: ("Lark", "2010-05-01", "Bo Reed"),
            990403: ("Lark", "2010-09-09", "Cy Moss"),
            990502: ("Carrow", "2013-10-18", "Kim Peirce"),
        }
        self.searched: list[tuple[str, int | None]] = []

    async def get_movie_full(self, movie_id: int, language: str = "en-US") -> TmdbMovie:
        title, released, director = self.films[movie_id]
        return TmdbMovie.model_validate(
            {
                "id": movie_id,
                "title": title,
                "original_title": title,
                "overview": "",
                "release_date": released,
                "credits": {
                    "crew": [
                        {
                            "id": 1,
                            "name": director,
                            "job": "Director",
                            "department": "Directing",
                            "credit_id": "c1",
                        }
                    ]
                },
            }
        )

    async def search_movie(
        self,
        query: str,
        year: int | None = None,
        page: int = 1,
        language: str = "en-US",
        include_adult: bool = False,
    ) -> SearchResults:
        self.searched.append((query, year))
        hits = [
            SearchResult(
                id=990502, title="Carrow", original_title="Carrow", release_date="2013-10-18"
            ),
            SearchResult(
                id=990501, title="Carrow", original_title="Carrow", release_date="1976-11-03"
            ),
        ]
        return SearchResults(results=hits)

    async def search_tv(
        self, query: str, page: int = 1, language: str = "en-US"
    ) -> TvSearchResults:
        hits = [
            TvSearchResult(id=990601, name="Show", first_air_date="2021-01-15"),
            TvSearchResult(id=990602, name="Show", first_air_date="1999-04-01"),
        ]
        return TvSearchResults(results=hits)


async def _film(
    db: AsyncSession, title: str, year: int, tmdb_id: int, director: str | None = None
) -> Movie:
    movie = Movie(
        id=uuid.uuid4(),
        title=title,
        original_title=title,
        year=year,
        media_type="film",
        tmdb_id=tmdb_id,
    )
    db.add(movie)
    await db.flush()
    if director:
        db.add(
            MovieCredit(id=uuid.uuid4(), movie_id=movie.id, person_name=director, role="director")
        )
        await db.flush()
    return movie


def _line(
    viewing: str, watched: str, title: str, year: int, rating: float | None = None
) -> dict[str, Any]:
    return {
        "action": "doubtful",
        "viewing_id": viewing,
        "watched_at": watched,
        "title": title,
        "year": year,
        "rating": rating,
        "is_rewatch": False,
    }


def _export(
    tmp_path: Path,
    review: list[dict[str, str]],
    backfill: dict[str, list[dict[str, Any]]],
    moves: list[dict[str, Any]],
) -> Path:
    folder = tmp_path / "recovery-2026-11-12"
    folder.mkdir()
    columns = [
        "person",
        "watched",
        "title",
        "year",
        "tier",
        "likely film",
        "needs",
        "why doubtful on 14 Oct",
    ]
    with (folder / "doubtful-review.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=columns)
        writer.writeheader()
        for row in review:
            writer.writerow({"needs": "", "why doubtful on 14 Oct": "", "likely film": "-", **row})
    for name, entries in backfill.items():
        (folder / f"{name.lower()}-backfill-amended.json").write_text(
            json.dumps({"entries": entries})
        )
    (tmp_path / "repoint.json").write_text(json.dumps({"moves": moves}))
    return tmp_path


def _review(
    person: str, watched: str, title: str, year: int, tier: str, likely: str = "-", why: str = ""
) -> dict[str, str]:
    return {
        "person": person,
        "watched": watched,
        "title": title,
        "year": str(year),
        "tier": tier,
        "likely film": likely,
        "why doubtful on 14 Oct": why,
    }


async def _world(
    api_session: AsyncSession, people: dict[str, Profile], tmp_path: Path
) -> dict[str, Any]:
    craig, mark = people["craig"].id, people["mark"].id
    quill = await _film(api_session, "Quill", 2005, 990401, "Ada Lane")
    wren = await _film(api_session, "Wren", 2020, 990404)
    carrow = await _film(api_session, "Carrow", 1976, 990501)
    plain = await _film(api_session, "Plain", 2001, 990701)
    # Wren's viewing was recorded after 12 Nov.
    api_session.add(
        WatchLog(
            id=uuid.uuid4(),
            movie_id=wren.id,
            user_id=craig,
            watched_at=date(2020, 6, 1),
            letterboxd_viewing_id="70003",
        )
    )
    watches = {}
    for key, movie, viewing in (
        ("asked", carrow, "70101"),
        ("moved", wren, "70102"),
        ("settled", plain, "70103"),
    ):
        watch = WatchLog(
            id=uuid.uuid4(),
            movie_id=movie.id,
            user_id=mark,
            watched_at=date(2023, 4, 1),
            letterboxd_viewing_id=viewing,
        )
        api_session.add(watch)
        watches[key] = watch
    await api_session.flush()
    review = [
        _review("Craig", "2013-12-24", "Quill", 2005, "2 likely", "Quill (2005) [tmdb 990401]"),
        _review(
            "Craig",
            "2014-01-02",
            "Lark",
            2010,
            "3 choice",
            "Lark (2010) [tmdb 990402]; Lark (2010) [tmdb 990403]",
        ),
        _review("Craig", "2020-06-01", "Wren", 2020, "2 likely", "Wren (2020) [tmdb 990404]"),
        _review(
            "Craig", "2021-03-23", "Show", 2021, "3 choice", why=TV.format(title="Show", year=2021)
        ),
        _review("Craig", "2015-05-05", "Twice", 2015, "2 likely", "Twice (2015) [tmdb 990405]"),
        _review("Mark", "2016-02-02", "Quill", 2005, "1 written", "Quill (2005) [tmdb 990401]"),
    ]
    backfill = {
        "Craig": [
            _line("70001", "2013-12-24", "Quill", 2005, 3.5),
            _line("70002", "2014-01-02", "Lark", 2010),
            _line("70003", "2020-06-01", "Wren", 2020),
            _line("70004", "2021-03-23", "Show", 2021),
            _line("70005", "2015-05-05", "Twice", 2015),
            _line("70006", "2015-05-05", "Twice", 2015),
        ],
        "Mark": [_line("70201", "2016-02-02", "Quill", 2005)],
    }
    moves = [
        {
            "action": "doubtful",
            "watch_id": str(watches["asked"].id),
            "viewing_id": "70101",
            "watched_at": "2023-04-01",
            "logged": "Carrow (2013)",
            "from_movie_id": str(carrow.id),
        },
        {
            "action": "doubtful",
            "watch_id": str(watches["moved"].id),
            "viewing_id": "70102",
            "watched_at": "2023-04-01",
            "logged": "Wren (2019)",
            "from_movie_id": str(carrow.id),
        },
        {
            "action": "doubtful",
            "watch_id": str(watches["settled"].id),
            "viewing_id": "70103",
            "watched_at": "2023-04-01",
            "logged": "Plain (2001)",
            "from_movie_id": str(plain.id),
        },
        {
            "action": "move",
            "watch_id": str(uuid.uuid4()),
            "viewing_id": "70104",
            "watched_at": "2023-04-01",
            "logged": "Other (2002)",
            "from_movie_id": str(plain.id),
        },
    ]
    return {
        "export": _export(tmp_path, review, backfill, moves),
        "people": {"Craig": craig, "Mark": mark},
        "quill": quill,
        "carrow": carrow,
        "watch": watches["asked"],
    }


def test_the_reviews_likely_films_are_read_in_order() -> None:
    films = seeding.likely_films(
        "Hitch (2005) [tmdb 8488]; Saw: The Final Chapter (2010) [tmdb 41439]; -"
    )
    assert films == [
        seeding.Candidate("Hitch", 2005, 8488),
        seeding.Candidate("Saw: The Final Chapter", 2010, 41439),
    ]
    assert seeding.likely_films("-") == []


async def test_planning_asks_each_line_still_unrecorded_and_says_why_it_left_the_rest(
    api_session: AsyncSession, people: dict[str, Profile], tmp_path: Path
) -> None:
    world = await _world(api_session, people, tmp_path)
    tmdb = FakeTmdb()
    plan = await seeding.plan_questions(api_session, tmdb, world["export"], world["people"])

    assert plan.counts() == {"Craig": 3, "Mark": 1}
    asked = {question.wording["title"]: question for _person, question in plan.questions}
    assert set(asked) == {
        "Quill (2005) in your diary",
        "Lark (2010) in your diary",
        "Show (2021) in your diary",
        "Carrow (2013) in your diary",
    }
    quill = asked["Quill (2005) in your diary"]
    assert (quill.kind, quill.assigned_to) == (diary.ENTRY, world["people"]["Craig"])
    assert quill.snapshot["viewingId"] == "70001" and quill.snapshot["rating"] == "3.5"
    first = quill.wording["choices"][0]
    assert (first["label"], first["movieId"]) == ("Quill (2005), Ada Lane", str(world["quill"].id))
    lark = [choice["label"] for choice in asked["Lark (2010) in your diary"].wording["choices"]]
    assert lark == ["Lark (2010), Bo Reed", "Lark (2010), Cy Moss", "None of these"]
    show = asked["Show (2021) in your diary"].wording["choices"]
    assert [(choice["label"], choice.get("tmdbTvId")) for choice in show] == [
        ("Show (2021), TV series", 990601),
        ("None of these", None),
    ]
    carrow = asked["Carrow (2013) in your diary"]
    assert (carrow.kind, carrow.target_id) == (diary.CORRECTION, world["watch"].id)
    assert carrow.wording["question"] == (
        "Your watch on 1 Apr 2023 is recorded as Carrow (1976). Which film was it?"
    )
    assert [choice["label"] for choice in carrow.wording["choices"]] == [
        "Carrow (2013), Kim Peirce",
        "None of these",
    ]
    assert tmdb.searched == [("Carrow", 2013)]
    assert sorted(reason.rsplit(": ", 1)[1] for reason in plan.left) == [
        "2 diary lines match it",
        "already on the film it was logged as",
        "moved since",
        "recorded since",
    ]


async def _asked(db: AsyncSession) -> int:
    count = await db.scalar(
        select(func.count())
        .select_from(AssignedReview)
        .where(AssignedReview.kind.in_(diary.DIARY_KINDS))
    )
    return int(count or 0)


async def test_applying_writes_only_the_approved_plan_and_only_once(
    api_session: AsyncSession, people: dict[str, Profile], tmp_path: Path
) -> None:
    world = await _world(api_session, people, tmp_path)
    plan = await seeding.plan_questions(api_session, FakeTmdb(), world["export"], world["people"])
    saved = {"version": seeding.PLAN_VERSION, "questions": plan.rows()}
    approved = {"Craig": 3, "Mark": 1}
    before = await _asked(api_session)

    with pytest.raises(SystemExit, match="hash"):
        await seeding.apply_plan(
            api_session, saved, "0" * 64, world["people"], people["craig"], approved
        )
    with pytest.raises(SystemExit, match="not the approved"):
        await seeding.apply_plan(
            api_session, saved, plan.digest(), world["people"], people["craig"]
        )
    swapped = [
        dict(row, assignedTo=str(world["people"]["Mark"])) if row["person"] == "Craig" else row
        for row in saved["questions"]
    ]
    with pytest.raises(SystemExit, match="its own person"):
        await seeding.apply_plan(
            api_session,
            {"questions": swapped},
            seeding.plan_hash(swapped),
            world["people"],
            people["craig"],
            approved,
        )
    assert await _asked(api_session) == before

    first = await seeding.apply_plan(
        api_session, saved, plan.digest(), world["people"], people["craig"], approved
    )
    again = await seeding.apply_plan(
        api_session, saved, plan.digest(), world["people"], people["craig"], approved
    )
    assert (first.written, first.already, again.written, again.already) == (4, 0, 0, 4)
    assert await _asked(api_session) == before + 4
