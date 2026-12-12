"""AI3 (#406): the doubtful Letterboxd diary as one-tap questions, on Postgres.

A diary entry's film tap writes the watch, keyed to its viewing id, with the line's date,
rating and rewatch flag; a correction's moves the watch. A replay writes nothing twice, "None of
these" writes nothing, and only the person the question is for answers, from what it offers.
"""

import uuid
from collections.abc import AsyncIterator, Callable
from datetime import date, datetime
from decimal import Decimal
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.main import app
from src.models.admin_action import AdminAction
from src.models.assigned_review import AssignedReview
from src.models.movie import Movie
from src.models.profile import Profile
from src.models.watch_log import WatchLog
from src.routers.movies import get_tmdb_client
from src.services import diary_questions as diary
from src.services.push_transport import set_push_sender
from src.tmdb.models import TvShow
from tests.test_needs_you_api import api_session as api_session
from tests.test_needs_you_api import client_as as client_as
from tests.test_needs_you_api import people as people

LINE = diary.DiaryLine("880001", date(2024, 3, 3), "Quill", 2005, Decimal("3.5"), True)


@pytest.fixture(autouse=True)
def _no_tmdb(monkeypatch: pytest.MonkeyPatch) -> None:
    """The tap adds a film the catalogue lacks as the backfill does with no TMDB: a bare row."""
    monkeypatch.setattr(settings, "tmdb_read_token", "")


async def _film(db: AsyncSession, title: str, year: int, tmdb_id: int) -> Movie:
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
    return movie


def _offer(movie: Movie) -> diary.Film:
    return diary.Film(movie.title, movie.year, "Ada Lane", movie.id, movie.tmdb_id)


async def _ask(db: AsyncSession, admin: Profile, question: diary.Question) -> AssignedReview:
    seeded = await diary.seed(db, [question], admin)
    assert seeded.written == 1
    row = await db.scalar(
        select(AssignedReview).where(
            AssignedReview.kind == question.kind,
            AssignedReview.target_id == question.target_id,
        )
    )
    assert row is not None
    return row


async def _answer(client: AsyncClient, row: AssignedReview, answer: str, revision: int) -> Response:
    return await client.post(
        f"/api/v1/needs-you/reviews/{row.id}/answer",
        json={"revision": revision, "answer": answer},
    )


async def _watches(db: AsyncSession, viewing_id: str) -> list[WatchLog]:
    found = await db.scalars(
        select(WatchLog)
        .where(WatchLog.letterboxd_viewing_id == viewing_id)
        .execution_options(populate_existing=True)
    )
    return list(found)


async def _card(client: AsyncClient, row: AssignedReview) -> dict[str, Any]:
    response = await client.get(f"/api/v1/needs-you/reviews/{row.id}")
    assert response.status_code == 200
    card: dict[str, Any] = response.json()
    return card


async def test_a_films_tap_records_the_diary_watch(
    api_session: AsyncSession,
    people: dict[str, Profile],
    client_as: Callable[[str], AsyncClient],
) -> None:
    quill = await _film(api_session, "Quill", 2005, 990101)
    other = await _film(api_session, "Quill", 2004, 990102)
    question = diary.entry_question(people["mark"].id, LINE, [_offer(quill), _offer(other)])
    row = await _ask(api_session, people["craig"], question)
    mark = client_as("mark")

    waiting = (await mark.get("/api/v1/needs-you")).json()["reviews"]
    card = next(review for review in waiting if review["id"] == str(row.id))
    assert card["kind"] == "diary_entry"
    assert card["title"] == "Quill (2005) in your diary"
    assert card["question"] == "Which film did you log on 3 Mar 2024 (rated 3.5, a rewatch)?"
    assert [choice["value"] for choice in card["choices"]] == ["film1", "film2", "none", "unsure"]
    assert card["choices"][0]["label"] == "Quill (2005), Ada Lane"
    assert card["choices"][2]["label"] == "None of these"
    assert (card["movieId"], card["status"], card["canAnswer"]) == (None, "open", True)

    response = await _answer(mark, row, "film1", 1)
    assert response.status_code == 200
    assert (response.json()["status"], response.json()["canAnswer"]) == ("resolved", False)
    [watch] = await _watches(api_session, "880001")
    assert (watch.user_id, watch.movie_id, watch.tmdb_id) == (people["mark"].id, quill.id, 990101)
    assert (watch.watched_at, watch.personal_rating, watch.is_rewatch) == (
        date(2024, 3, 3),
        Decimal("3.5"),
        True,
    )
    audit = await api_session.scalar(
        select(AdminAction).where(
            AdminAction.target_id == str(row.id), AdminAction.action_type == "update"
        )
    )
    assert audit is not None and audit.user_id == people["mark"].id
    assert audit.changes["answer"] == {"from": None, "to": "film1"}
    assert audit.changes["recorded"]["watchId"] == str(watch.id)
    waiting = (await mark.get("/api/v1/needs-you")).json()["reviews"]
    assert str(row.id) not in [review["id"] for review in waiting]


async def test_a_replay_writes_nothing_twice_and_a_recorded_question_takes_no_other_answer(
    api_session: AsyncSession,
    people: dict[str, Profile],
    client_as: Callable[[str], AsyncClient],
) -> None:
    quill = await _film(api_session, "Quill", 2005, 990111)
    row = await _ask(
        api_session, people["craig"], diary.entry_question(people["mark"].id, LINE, [_offer(quill)])
    )
    mark = client_as("mark")
    assert (await _answer(mark, row, "film1", 1)).status_code == 200
    # The lost answer's replay, at the revision it was sent with: the same answer, nothing more.
    replay = await _answer(mark, row, "film1", 1)
    assert replay.status_code == 200 and replay.json()["answer"] == "film1"
    assert len(await _watches(api_session, "880001")) == 1
    assert (await _answer(mark, row, "none", 2)).status_code == 409
    assert len(await _watches(api_session, "880001")) == 1


async def test_a_film_the_catalogue_lacks_is_added_before_its_watch(
    api_session: AsyncSession,
    people: dict[str, Profile],
    client_as: Callable[[str], AsyncClient],
) -> None:
    film = diary.Film("Quill", 2005, "Ada Lane", None, 990121)
    row = await _ask(
        api_session, people["craig"], diary.entry_question(people["craig"].id, LINE, [film])
    )
    response = await _answer(client_as("craig"), row, "film1", 1)
    assert response.status_code == 200
    added = await api_session.scalar(select(Movie).where(Movie.tmdb_id == 990121))
    assert added is not None and (added.title, added.year) == ("Quill", 2005)
    [watch] = await _watches(api_session, "880001")
    assert (watch.user_id, watch.movie_id, watch.tmdb_id) == (people["craig"].id, added.id, 990121)


async def test_a_series_is_made_from_tmdb_when_the_catalogue_lacks_it(
    api_session: AsyncSession,
    people: dict[str, Profile],
    client_as: Callable[[str], AsyncClient],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "tmdb_read_token", "test-token")

    class Series:
        async def get_tv_full(self, tv_id: int, language: str = "en-US") -> TvShow:
            return TvShow.model_validate(
                {"id": tv_id, "name": "Quill Files", "first_air_date": "2020-03-20"}
            )

        async def get_movie_full(self, movie_id: int, language: str = "en-US") -> Any:
            raise AssertionError("a series is not a film")

    async def series() -> AsyncIterator[Series]:
        yield Series()

    line = diary.DiaryLine("880003", date(2020, 4, 1), "Quill Files", 2020, None, False)
    show = diary.Film("Quill Files", 2020, None, None, None, tmdb_tv_id=990201)
    assert show.label == "Quill Files (2020), TV series"
    row = await _ask(
        api_session, people["craig"], diary.entry_question(people["craig"].id, line, [show])
    )
    app.dependency_overrides[get_tmdb_client] = series
    try:
        response = await _answer(client_as("craig"), row, "film1", 1)
    finally:
        app.dependency_overrides.pop(get_tmdb_client, None)
    assert response.status_code == 200
    made = await api_session.scalar(select(Movie).where(Movie.tmdb_tv_id == 990201))
    assert made is not None and made.title == "Quill Files"
    [watch] = await _watches(api_session, "880003")
    assert (watch.movie_id, watch.tmdb_id, watch.personal_rating) == (made.id, None, None)


async def test_none_of_these_records_nothing_and_settles_the_question(
    api_session: AsyncSession,
    people: dict[str, Profile],
    client_as: Callable[[str], AsyncClient],
) -> None:
    quill = await _film(api_session, "Quill", 2005, 990131)
    row = await _ask(
        api_session, people["craig"], diary.entry_question(people["mark"].id, LINE, [_offer(quill)])
    )
    mark = client_as("mark")
    response = await _answer(mark, row, "none", 1)
    assert response.status_code == 200
    assert (response.json()["status"], response.json()["canAnswer"]) == ("resolved", False)
    assert await _watches(api_session, "880001") == []
    assert (await _answer(mark, row, "film1", 2)).status_code == 409
    assert await _watches(api_session, "880001") == []


async def test_only_its_person_answers_and_only_from_what_it_offers(
    api_session: AsyncSession,
    people: dict[str, Profile],
    client_as: Callable[[str], AsyncClient],
) -> None:
    quill = await _film(api_session, "Quill", 2005, 990141)
    row = await _ask(
        api_session, people["craig"], diary.entry_question(people["mark"].id, LINE, [_offer(quill)])
    )
    # Mark's diary is his: Craig cannot even read the question, so it is not found for him.
    assert (await _answer(client_as("craig"), row, "film1", 1)).status_code == 404
    mark = client_as("mark")
    assert (await _answer(mark, row, "film2", 1)).status_code == 422  # one film offered
    assert (await _answer(mark, row, "1997", 1)).status_code == 422
    assert await _watches(api_session, "880001") == []
    # "Not sure yet" leaves it open, still Mark's to answer.
    unsure = await _answer(mark, row, "unsure", 1)
    assert (unsure.json()["status"], unsure.json()["canAnswer"]) == ("open", True)
    assert (await _answer(mark, row, "film1", 2)).status_code == 200


async def test_a_corrections_tap_moves_the_watch(
    api_session: AsyncSession,
    people: dict[str, Profile],
    client_as: Callable[[str], AsyncClient],
) -> None:
    wrong = await _film(api_session, "Carrow", 1976, 990301)
    right = await _film(api_session, "Carrow", 2013, 990302)
    watch = WatchLog(
        id=uuid.uuid4(),
        movie_id=wrong.id,
        user_id=people["craig"].id,
        watched_at=date(2023, 4, 1),
        letterboxd_viewing_id="880002",
        # As the live corrections' watches: no TMDB id of their own.
        tmdb_id=None,
    )
    api_session.add(watch)
    await api_session.flush()
    line = diary.DiaryLine("880002", date(2023, 4, 1), "Carrow", 2013, None, False)
    question = diary.correction_question(
        people["craig"].id, watch.id, line, _offer(wrong), [_offer(right)]
    )
    row = await _ask(api_session, people["craig"], question)
    craig = client_as("craig")
    card = await _card(craig, row)
    assert card["question"] == (
        "Your watch on 1 Apr 2023 is recorded as Carrow (1976). Which film was it?"
    )
    assert (card["movieId"], card["status"]) == (str(wrong.id), "open")

    response = await _answer(craig, row, "film1", 1)
    assert response.status_code == 200 and response.json()["status"] == "resolved"
    [moved] = await _watches(api_session, "880002")
    assert (moved.id, moved.movie_id, moved.tmdb_id) == (watch.id, right.id, 990302)
    audit = await api_session.scalar(
        select(AdminAction).where(
            AdminAction.target_id == str(row.id), AdminAction.action_type == "update"
        )
    )
    assert audit is not None and audit.user_id == people["craig"].id
    assert audit.changes["moved"]["from"] == {"movieId": str(wrong.id), "tmdbId": None}


async def test_a_question_settled_another_way_meanwhile_takes_no_answer(
    api_session: AsyncSession,
    people: dict[str, Profile],
    client_as: Callable[[str], AsyncClient],
) -> None:
    quill = await _film(api_session, "Quill", 2005, 990151)
    stray = await _film(api_session, "Quill", 1990, 990152)
    elsewhere = await _film(api_session, "Quill", 1971, 990153)
    entry = await _ask(
        api_session, people["craig"], diary.entry_question(people["mark"].id, LINE, [_offer(quill)])
    )
    # The diary feed records the viewing before Mark answers.
    api_session.add(
        WatchLog(
            id=uuid.uuid4(),
            movie_id=stray.id,
            user_id=people["mark"].id,
            watched_at=date(2024, 3, 3),
            letterboxd_viewing_id="880001",
        )
    )
    watch = WatchLog(
        id=uuid.uuid4(),
        movie_id=stray.id,
        user_id=people["mark"].id,
        watched_at=date(2023, 4, 1),
        letterboxd_viewing_id="880004",
    )
    api_session.add(watch)
    await api_session.flush()
    line = diary.DiaryLine("880004", date(2023, 4, 1), "Quill", 2005, None, False)
    correction = await _ask(
        api_session,
        people["craig"],
        diary.correction_question(
            people["mark"].id, watch.id, line, _offer(stray), [_offer(quill)]
        ),
    )
    mark = client_as("mark")
    assert (await _card(mark, correction))["status"] == "open"
    # Mark moves the watch himself before he answers: nothing is left to ask.
    watch.movie_id = elsewhere.id
    await api_session.flush()
    assert (await _card(mark, entry))["status"] == "resolved"
    moved = await _card(mark, correction)
    assert (moved["status"], moved["canAnswer"], moved["movieId"]) == (
        "resolved",
        False,
        str(elsewhere.id),
    )
    assert (await _answer(mark, entry, "film1", 1)).status_code == 409
    assert (await _answer(mark, correction, "film1", 1)).status_code == 409
    assert len(await _watches(api_session, "880001")) == 1
    [still] = await _watches(api_session, "880004")
    assert still.movie_id == elsewhere.id
    # Deleted, it is settled as well, and the card still names the film it was on.
    watch.deleted_at = datetime(2026, 12, 12)
    await api_session.flush()
    gone = await _card(mark, correction)
    assert (gone["status"], gone["movieId"]) == ("resolved", str(stray.id))


async def test_each_person_reads_only_their_own_diary_and_it_stays_theirs(
    api_session: AsyncSession,
    people: dict[str, Profile],
    client_as: Callable[[str], AsyncClient],
) -> None:
    """Craig and Mark read each other's other questions (AE8, #355), never each other's diary:
    Needs you shows each their own. Nor can a diary question move to someone else."""
    quill = await _film(api_session, "Quill", 2005, 990171)
    marks = await _ask(
        api_session, people["craig"], diary.entry_question(people["mark"].id, LINE, [_offer(quill)])
    )
    line = diary.DiaryLine("880005", date(2024, 3, 4), "Quill", 2005, None, False)
    craigs = await _ask(
        api_session,
        people["craig"],
        diary.entry_question(people["craig"].id, line, [_offer(quill)]),
    )
    craig, mark = client_as("craig"), client_as("mark")
    assert [r["id"] for r in (await mark.get("/api/v1/needs-you")).json()["reviews"]] == [
        str(marks.id)
    ]
    assert [r["id"] for r in (await craig.get("/api/v1/needs-you")).json()["reviews"]] == [
        str(craigs.id)
    ]
    assert [r["id"] for r in (await mark.get("/api/v1/needs-you/reviews")).json()] == [
        str(marks.id)
    ]
    assert (await mark.get(f"/api/v1/needs-you/reviews/{craigs.id}")).status_code == 404
    # The admin's inspection of everyone's questions leaves out Mark's diary too.
    everyone = (await craig.get("/api/v1/needs-you/reviews?allAssignees=true")).json()
    assert [r["id"] for r in everyone] == [str(craigs.id)]
    assert (await craig.get(f"/api/v1/needs-you/reviews/{marks.id}")).status_code == 404
    moved = await craig.patch(
        f"/api/v1/needs-you/reviews/{craigs.id}/assignee",
        json={"revision": 1, "assignedTo": str(people["mark"].id)},
    )
    assert moved.status_code == 422
    assert (await _card(mark, marks))["canAnswer"] is True
    assert (await _card(craig, craigs))["assignedTo"] == str(people["craig"].id)


class _NoPush:
    def __getattr__(self, name: str) -> Any:
        raise AssertionError(f"seeding reached the push transport ({name})")


async def test_seeding_asks_once_and_sends_no_push(
    api_session: AsyncSession, people: dict[str, Profile]
) -> None:
    quill = await _film(api_session, "Quill", 2005, 990161)
    question = diary.entry_question(people["mark"].id, LINE, [_offer(quill)])
    set_push_sender(_NoPush())  # type: ignore[arg-type]
    try:
        first = await diary.seed(api_session, [question], people["craig"])
        again = await diary.seed(api_session, [question], people["craig"])
    finally:
        set_push_sender(None)
    assert (first.written, first.already, again.written, again.already) == (1, 0, 0, 1)
    asked = await api_session.scalar(
        select(func.count())
        .select_from(AssignedReview)
        .where(AssignedReview.target_id == question.target_id)
    )
    assert asked == 1
    created = await api_session.scalar(
        select(AdminAction).where(
            AdminAction.target_table == "assigned_reviews",
            AdminAction.action_type == "create",
            AdminAction.changes["targetId"].astext == str(question.target_id),
        )
    )
    assert created is not None and created.user_id == people["craig"].id
    assert created.changes["seededBy"] == "seed_diary_questions"


def test_a_question_offers_one_to_three_films() -> None:
    films = [diary.Film(f"F{n}", 2000 + n, None, None, n) for n in range(4)]
    with pytest.raises(ValueError):
        diary.entry_question(uuid.uuid4(), LINE, [])
    with pytest.raises(ValueError):
        diary.entry_question(uuid.uuid4(), LINE, films)
    words = diary.entry_question(uuid.uuid4(), LINE, films[:3]).wording
    assert [choice["value"] for choice in words["choices"]] == ["film1", "film2", "film3", "none"]
    # One target per person and viewing: the same line seeded twice meets the unique index.
    person = uuid.uuid4()
    assert diary.entry_target(person, "1") == diary.entry_target(person, "1")
    assert diary.entry_target(person, "1") != diary.entry_target(uuid.uuid4(), "1")
