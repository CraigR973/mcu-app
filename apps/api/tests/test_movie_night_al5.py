"""AL5 (#422): before and after. A night from a film, a new time, the day's reminder, and "Did you
watch it?" the morning after.

**What this proves:** everyone who was in is asked once, from six the next morning, and nothing is
logged unless somebody says so; an answer is for everyone or for one person, dated the evening it
was for, never a second viewing, and taken back exactly; a settled night closes itself; a night can
start with a film on it; whoever started it can give it a new time and everyone else hears; a
planned night is mentioned again on its day; and one that is called off says so.

Two people answering in the same instant need two transactions, so that case is in
`test_movie_night_concurrency.py`.
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from httpx import Response
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie import Movie
from src.models.movie_night import MovieNightParticipant, MovieNightSession, MovieNightSuggestion
from src.models.notification import Notification
from src.models.profile import Profile
from src.models.watch_log import WatchLog
from src.services.movie_night import sessions as night_sessions
from src.services.movie_night.closing import close_due, evening_gone_at
from src.services.movie_night.deciding import end, move, settle
from src.services.movie_night.diary import film_row, say_watched, take_it_back
from src.services.movie_night.home import did_you_watch
from src.services.movie_night.reminding import remind_planned
from src.services.movie_night.sessions import morning_after, the_evening
from src.services.reminders import run_reminders
from tests.test_movie_night_ae10 import _film, _night, _reload, _watch
from tests.test_movie_night_al2 import _list, _read
from tests.test_movie_night_al2 import _tmdb as _tmdb
from tests.test_movie_night_al3 import _home, _start, _told
from tests.test_movie_night_al4 import (
    _agreed,
    _cards,
    _leave,
    _person_on,
    _post,
    _quiet,
    _said_to,
    _say,
    _settle,
    _three,
)
from tests.test_movie_night_send import RecordingSender, _as, _person, _phone
from tests.test_movie_night_send import _clear_overrides as _clear_overrides
from tests.test_movie_night_send import db as db
from tests.test_movie_night_send import pushes as pushes
from tests.unique_ids import unique_id

LONDON = ZoneInfo("Europe/London")


async def _last_night(
    db: AsyncSession,
    *people: Profile,
    ago: timedelta = timedelta(hours=26),
    cant: tuple[Profile, ...] = (),
) -> MovieNightSession:
    """Everyone picked it and settled on it, that long ago: its evening has gone. ``cant`` were
    on it too, and then couldn't make it."""
    night, (card,) = await _agreed(db, *people, *cant, films=("Heat",))
    for person in cant:
        await _leave(db, person, night)
    await _settle(db, people[0], night, card)
    await db.execute(
        update(MovieNightSession)
        .where(MovieNightSession.id == night.id)
        .values(settled_at_utc=utcnow() - ago, created_at=utcnow() - ago - timedelta(hours=1))
    )
    return await _reload(db, night)


async def _film_of(db: AsyncSession, night: MovieNightSession) -> Movie:
    card = await db.get(MovieNightSuggestion, night.settled_suggestion_id)
    assert card is not None
    movie = await film_row(db, card)
    assert movie is not None
    return movie


async def _diaries(db: AsyncSession, film: Movie) -> dict[uuid.UUID, list[WatchLog]]:
    """Every viewing of ``film`` not in the Trash, by whose it is."""
    rows = await db.scalars(
        select(WatchLog)
        .where(WatchLog.movie_id == film.id, WatchLog.deleted_at.is_(None))
        .order_by(WatchLog.watched_at)
        .execution_options(populate_existing=True)
    )
    diaries: dict[uuid.UUID, list[WatchLog]] = {}
    for row in rows:
        diaries.setdefault(row.user_id, []).append(row)
    return diaries


async def _answer(
    db: AsyncSession,
    who: Profile,
    night: MovieNightSession,
    watched: bool | None,
    *,
    everyone: bool = True,
) -> dict:
    return await _say(db, who, night, "log", {"watched": watched, "everyone": everyone})


async def _refused(
    db: AsyncSession, who: Profile, night: MovieNightSession, what: str, body: dict
) -> tuple[int, str]:
    answer: Response = await _post(db, who, night, what, body)
    return answer.status_code, answer.json()["detail"]


async def _asked(db: AsyncSession, who: Profile) -> list[dict]:
    return list((await _home(db, who))["didYouWatch"])


def _who(people: list[dict]) -> set[uuid.UUID]:
    return {uuid.UUID(person["id"]) for person in people}


# ---------------------------------------------------------------------------
# Who is asked, and when
# ---------------------------------------------------------------------------


async def test_everyone_who_was_in_is_asked_the_morning_after(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    robin = await _person(db, "Robin")
    night = await _last_night(db, craig, mark, cant=(sam,))
    day = the_evening(night)
    film = await _film_of(db, night)
    assert day is not None

    (asked,) = await _asked(db, craig)

    assert asked == {
        "sessionId": str(night.id),
        "movieId": str(film.id),
        "title": "Heat",
        "posterPath": None,
        "day": day[0].isoformat(),
        "plannedStart": None,
        "withNames": [mark.display_name],
        "watchedNames": [],
        "justYou": False,
        # AO1 (#434): only a night nobody settled has films to choose from.
        "choices": [],
    }
    assert [ask["withNames"] for ask in await _asked(db, mark)] == [[craig.display_name]]
    assert await _asked(db, sam) == [], "Sam couldn't make it"
    assert await _asked(db, robin) == [], "Robin was never on it"
    # It is a question, not something to buzz a phone about.
    said = [title for who in (craig, mark) for title, _ in await _said_to(db, who)]
    assert not [title for title in said if "watch" in title]


async def test_nobody_is_asked_before_six_or_after_a_week(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, (heat,) = await _agreed(db, craig, mark, films=("Heat",))
    # Settled at nine one July evening. Six in London is five in UTC.
    await settle(
        db,
        session=night,
        user=craig,
        suggestion_id=uuid.UUID(heat),
        now=datetime(2031, 7, 15, 20, 0),
    )

    async def asked_at(now: datetime) -> int:
        return len(await did_you_watch(db, mark, now))

    assert await asked_at(datetime(2031, 7, 15, 23, 0)) == 0, "the film may still be on"
    assert await asked_at(datetime(2031, 7, 16, 4, 59)) == 0
    assert await asked_at(datetime(2031, 7, 16, 5, 0)) == 1
    assert await asked_at(datetime(2031, 7, 23, 5, 0)) == 1
    assert await asked_at(datetime(2031, 7, 23, 5, 1)) == 0, "Home stops asking after a week"


async def test_a_planned_night_is_asked_about_after_its_own_evening(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """Settled on Monday for Saturday: nobody has watched it on Tuesday."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    saturday = datetime(2031, 1, 18, 20, 0)
    night, (heat,) = await _agreed(db, craig, mark, films=("Heat",), planned=saturday)
    await settle(
        db,
        session=night,
        user=craig,
        suggestion_id=uuid.UUID(heat),
        now=datetime(2031, 1, 13, 21, 0),
    )

    assert await did_you_watch(db, mark, datetime(2031, 1, 14, 9, 0)) == []
    (ask,) = await did_you_watch(db, mark, datetime(2031, 1, 19, 6, 0))
    assert (ask.day, ask.plannedStart) == (date(2031, 1, 18), saturday)


async def test_the_nights_own_page_goes_on_asking(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _last_night(db, craig, mark, ago=timedelta(days=30))

    assert await _asked(db, craig) == []
    craigs = await _read(db, craig, night)

    assert craigs["status"] == "ended"
    assert craigs["watched"] == {
        "day": the_evening(night)[0].isoformat(),  # type: ignore[index]
        "asked": True,
        "justYou": False,
        "you": None,
        "canUndo": False,
        "by": [],
        "viewing": None,
        # AO1 (#434): only a night nobody settled has films to choose from, or a film by rule.
        "choices": [],
        "byRule": False,
    }


async def test_a_night_with_nothing_settled_asks_nobody(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """A match is not an answer to which film it was: two were agreed on, and their evening has
    not gone, as the picks were made just now. Once it has, AO1 (#434) asks which."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, _ = await _agreed(db, craig, mark)
    night.created_at = utcnow() - timedelta(days=3)
    await db.flush()

    assert await _asked(db, craig) == []
    assert (await _read(db, craig, night))["watched"] is None
    assert await _refused(db, craig, night, "log", {}) == (
        409,
        "Nobody settled on a film for that night",
    )


async def test_a_night_called_off_before_its_time_asks_nobody(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _last_night(db, craig, mark, ago=timedelta(days=4))
    night.planned_start_utc = utcnow() - timedelta(days=2)
    night.status, night.ended_at_utc = "ended", utcnow() - timedelta(days=3)
    await db.flush()

    assert await _asked(db, craig) == []
    assert (await _read(db, craig, night))["watched"] is None
    assert await _refused(db, craig, night, "log", {}) == (409, "That movie night was called off")

    # Ended once it had started is only somebody tidying up: they may well have watched it.
    night.ended_at_utc = utcnow() - timedelta(days=2) + timedelta(minutes=10)
    await db.flush()
    assert len(await _asked(db, craig)) == 1


async def test_somebody_whose_diary_already_has_it_is_not_asked(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """Letterboxd is read each morning: it may have answered for them (#407)."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _last_night(db, craig, mark)
    film = await _film_of(db, night)
    day = the_evening(night)[0]  # type: ignore[index]
    await _watch(db, mark, film, day=day, viewing_id="910000001")

    assert await _asked(db, mark) == []
    (craigs,) = await _asked(db, craig)
    assert (craigs["watchedNames"], craigs["justYou"]) == ([mark.display_name], True)
    marks = (await _read(db, mark, night))["watched"]
    assert (marks["asked"], marks["you"], marks["canUndo"]) == (False, True, False)
    assert _who(marks["by"]) == {mark.id}


# ---------------------------------------------------------------------------
# What an answer does
# ---------------------------------------------------------------------------


async def test_yes_for_everyone_is_one_viewing_each_dated_the_evening(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night = await _last_night(db, craig, mark, ago=timedelta(days=3), cant=(sam,))
    film = await _film_of(db, night)
    day = the_evening(night)[0]  # type: ignore[index]
    await _watch(db, craig, film, day=date(2020, 10, 31))

    said = await _answer(db, craig, night, True)

    diaries = await _diaries(db, film)
    assert [seen.watched_at for seen in diaries[craig.id]] == [date(2020, 10, 31), day]
    assert [(seen.watched_at, seen.is_rewatch) for seen in diaries[mark.id]] == [(day, False)]
    assert diaries[craig.id][1].is_rewatch is True, "Craig had seen it in 2020"
    assert sam.id not in diaries
    assert day < (utcnow() - timedelta(days=2)).date(), "the evening, not the day it was answered"

    watched = said["watched"]
    assert (watched["asked"], watched["you"], watched["canUndo"]) == (False, True, True)
    assert _who(watched["by"]) == {craig.id, mark.id}
    assert watched["viewing"] == {"id": str(diaries[craig.id][1].id), "rating": None}
    assert await _asked(db, craig) == [] == await _asked(db, mark)


async def test_just_me_leaves_the_others_to_be_asked_for_themselves(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night = await _last_night(db, craig, mark, sam)
    film = await _film_of(db, night)

    await _answer(db, mark, night, True, everyone=False)

    assert set(await _diaries(db, film)) == {mark.id}
    assert await _asked(db, mark) == []
    (craigs,) = await _asked(db, craig)
    assert set(craigs["withNames"]) == {mark.display_name, sam.display_name}
    assert (craigs["watchedNames"], craigs["justYou"]) == ([mark.display_name], True)

    # Craig fell asleep. Sam is asked still.
    said = await _answer(db, craig, night, False, everyone=False)
    assert (said["watched"]["you"], said["watched"]["asked"]) == (False, False)
    assert set(await _diaries(db, film)) == {mark.id}
    assert len(await _asked(db, sam)) == 1


async def test_we_didnt_logs_nothing_and_asks_nobody_again(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _last_night(db, craig, mark)
    film = await _film_of(db, night)

    said = await _answer(db, craig, night, False)

    assert (said["watched"]["you"], said["watched"]["by"]) == (False, [])
    assert said["match"]["loggedAt"] is None
    assert await _diaries(db, film) == {}
    assert await _asked(db, craig) == [] == await _asked(db, mark)
    assert (await _read(db, mark, night))["watched"]["you"] is False


async def test_we_didnt_is_not_said_of_somebody_whose_diary_says_they_did(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _last_night(db, craig, mark)
    film = await _film_of(db, night)
    await _watch(db, mark, film, day=the_evening(night)[0])  # type: ignore[index]

    await _answer(db, craig, night, False)

    marks = (await _read(db, mark, night))["watched"]
    assert (marks["you"], marks["canUndo"]) == (True, False)
    assert set(await _diaries(db, film)) == {mark.id}


@pytest.mark.parametrize("apart", [-1, 0, 1])
async def test_nobody_gets_a_second_viewing_of_the_same_evening(
    db: AsyncSession, pushes: RecordingSender, apart: int
) -> None:
    """Logged on Letterboxd past midnight, or on a phone a day out: it is the same one."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _last_night(db, craig, mark, ago=timedelta(days=3))
    film = await _film_of(db, night)
    day = the_evening(night)[0]  # type: ignore[index]
    marks = await _watch(
        db, mark, film, day=day + timedelta(days=apart), rating="4.0", viewing_id="910000002"
    )

    said = await _answer(db, craig, night, True)

    diaries = await _diaries(db, film)
    assert [seen.id for seen in diaries[mark.id]] == [marks.id]
    assert len(diaries[craig.id]) == 1
    assert _who(said["watched"]["by"]) == {craig.id, mark.id}
    marks_night = (await _read(db, mark, night))["watched"]
    assert marks_night["viewing"] == {"id": str(marks.id), "rating": 4.0}


async def test_seen_two_days_before_is_another_viewing(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _last_night(db, craig, mark)
    film = await _film_of(db, night)
    day = the_evening(night)[0]  # type: ignore[index]
    await _watch(db, mark, film, day=day - timedelta(days=2))

    assert len(await _asked(db, mark)) == 1
    await _answer(db, craig, night, True)

    assert [(seen.watched_at, seen.is_rewatch) for seen in (await _diaries(db, film))[mark.id]] == [
        (day - timedelta(days=2), False),
        (day, True),
    ]


async def test_the_first_answer_stands_and_the_same_one_again_changes_nothing(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _last_night(db, craig, mark)
    film = await _film_of(db, night)
    await _answer(db, craig, night, True)

    again = await _answer(db, mark, night, True)

    assert again["watched"]["you"] is True
    assert {who: len(seen) for who, seen in (await _diaries(db, film)).items()} == {
        craig.id: 1,
        mark.id: 1,
    }
    no = {"watched": False, "everyone": True}
    assert await _refused(db, mark, night, "log", no) == (
        409,
        f"{craig.display_name} has already logged it for you",
    )
    assert await _refused(db, craig, night, "log", no) == (
        409,
        "You have already said. Undo that first",
    )


async def test_somebody_who_said_they_didnt_is_not_overruled(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night = await _last_night(db, craig, mark, sam)
    film = await _film_of(db, night)
    await _answer(db, mark, night, False, everyone=False)

    said = await _answer(db, craig, night, True)

    assert set(await _diaries(db, film)) == {craig.id, sam.id}
    assert _who(said["watched"]["by"]) == {craig.id, sam.id}
    await _answer(db, sam, night, None)
    assert await _refused(db, mark, night, "log", {"watched": True}) == (
        409,
        "You have already said. Undo that first",
    )


async def test_whoever_was_not_in_cannot_say(db: AsyncSession, pushes: RecordingSender) -> None:
    craig, mark, sam = await _three(db)
    robin = await _person(db, "Robin")
    night = await _last_night(db, craig, mark, cant=(sam,))

    assert await _refused(db, sam, night, "log", {"watched": True}) == (
        409,
        "Only whoever was in can say",
    )
    assert (await _post(db, robin, night, "log", {"watched": True})).status_code == 404
    sams = (await _read(db, sam, night))["watched"]
    assert (sams["asked"], sams["you"]) == (False, None)


async def test_nothing_is_logged_for_a_night_still_to_come(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, (heat,) = await _agreed(
        db, craig, mark, films=("Heat",), planned=utcnow() + timedelta(days=2)
    )
    await _settle(db, craig, night, heat)

    assert await _refused(db, craig, night, "log", {}) == (
        409,
        "That movie night hasn't happened yet",
    )


async def test_a_build_from_before_al5_still_logs_for_everyone(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """Its button posts nothing at all, on the evening itself."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, (heat,) = await _agreed(db, craig, mark, films=("Heat",))
    await _settle(db, craig, night, heat)
    film = await _film_of(db, await _reload(db, night))

    async with _as(db, craig) as client:
        answer = await client.post(f"/api/v1/movie-night/{night.id}/log")

    assert answer.status_code == 200, answer.text
    assert answer.json()["settled"]["film"]["loggedAt"] is not None
    assert set(await _diaries(db, film)) == {craig.id, mark.id}


async def test_a_night_logged_before_al5_is_not_asked_about(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """Its button spoke for everyone who was in, and kept only the film and the moment."""
    craig, mark, sam = await _three(db)
    night = await _last_night(db, craig, mark, cant=(sam,))
    night.logged_suggestion_id, night.logged_at_utc = night.settled_suggestion_id, utcnow()
    await db.flush()

    assert await _asked(db, craig) == [] == await _asked(db, mark)
    craigs = (await _read(db, craig, night))["watched"]
    assert (craigs["asked"], craigs["you"], craigs["canUndo"]) == (False, True, False)
    assert _who(craigs["by"]) == {craig.id, mark.id}
    # A second tap there did nothing, and still does.
    await _answer(db, mark, night, True)
    assert await _diaries(db, await _film_of(db, night)) == {}


async def test_a_film_in_the_trash_is_not_logged_but_can_be_said_no_to(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _last_night(db, craig, mark)
    film = await _film_of(db, night)
    film.deleted_at = utcnow()
    await db.flush()

    assert await _refused(db, craig, night, "log", {}) == (409, "That film is in the Trash")
    assert len(await _asked(db, craig)) == 1
    assert (await _answer(db, craig, night, False))["watched"]["you"] is False


# ---------------------------------------------------------------------------
# Taking it back
# ---------------------------------------------------------------------------


async def test_undo_takes_back_exactly_what_was_said(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _last_night(db, craig, mark)
    film = await _film_of(db, night)
    old = await _watch(db, craig, film, day=date(2020, 10, 31))
    await _answer(db, craig, night, True)

    said = await _answer(db, craig, night, None)

    diaries = await _diaries(db, film)
    assert {who: [seen.id for seen in rows] for who, rows in diaries.items()} == {
        craig.id: [old.id]
    }
    assert (said["watched"]["asked"], said["watched"]["you"], said["match"]["loggedAt"]) == (
        True,
        None,
        None,
    )
    assert len(await _asked(db, craig)) == len(await _asked(db, mark)) == 1
    # Asked again, and answered again: one viewing, not two.
    await _answer(db, mark, night, True)
    assert len((await _diaries(db, film))[mark.id]) == 1


async def test_undoing_just_me_leaves_everybody_elses(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _last_night(db, craig, mark)
    film = await _film_of(db, night)
    await _answer(db, mark, night, True, everyone=False)
    await _answer(db, craig, night, True, everyone=False)

    said = await _answer(db, craig, night, None)

    assert set(await _diaries(db, film)) == {mark.id}
    assert _who(said["watched"]["by"]) == {mark.id}
    assert said["match"]["loggedAt"] is not None, "Mark watched it"


async def test_whoever_was_spoken_for_can_take_back_what_was_said_of_them(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """Craig logged it for both. Mark had gone to bed."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _last_night(db, craig, mark)
    film = await _film_of(db, night)
    await _answer(db, craig, night, True)
    assert (await _read(db, mark, night))["watched"]["canUndo"] is True

    await _answer(db, mark, night, None)

    assert set(await _diaries(db, film)) == {craig.id}
    (marks,) = await _asked(db, mark)
    assert (marks["watchedNames"], marks["justYou"]) == ([craig.display_name], True)
    assert await _asked(db, craig) == []
    said = await _answer(db, mark, night, False, everyone=False)
    assert _who(said["watched"]["by"]) == {craig.id}


async def test_undo_leaves_a_viewing_somebody_else_has_made_their_own(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """Craig logged it for all three; Mark has rated his since, and Sam's is on Letterboxd."""
    craig, mark, sam = await _three(db)
    night = await _last_night(db, craig, mark, sam)
    film = await _film_of(db, night)
    await _answer(db, craig, night, True)
    diaries = await _diaries(db, film)
    diaries[mark.id][0].personal_rating = Decimal("4.5")
    diaries[sam.id][0].letterboxd_viewing_id = "910000003"
    await db.flush()

    said = await _answer(db, craig, night, None)

    assert set(await _diaries(db, film)) == {mark.id, sam.id}
    assert _who(said["watched"]["by"]) == {mark.id, sam.id}
    assert (said["watched"]["asked"], said["watched"]["justYou"]) == (True, True)
    assert await _asked(db, mark) == []


async def test_undo_leaves_your_own_once_letterboxd_has_it(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _last_night(db, craig, mark)
    film = await _film_of(db, night)
    await _answer(db, craig, night, True, everyone=False)
    (await _diaries(db, film))[craig.id][0].letterboxd_viewing_id = "910000004"
    await db.flush()

    said = await _answer(db, craig, night, None)

    assert set(await _diaries(db, film)) == {craig.id}
    watched = said["watched"]
    assert (watched["asked"], watched["you"], watched["canUndo"]) == (False, True, False)


async def test_undoing_we_didnt_asks_again(db: AsyncSession, pushes: RecordingSender) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _last_night(db, craig, mark)
    await _answer(db, craig, night, False)

    said = await _answer(db, craig, night, None)

    assert said["watched"]["asked"] is True
    assert len(await _asked(db, mark)) == 1


async def test_everyone_watching_the_night_hears_an_answer_once(
    db: AsyncSession, pushes: RecordingSender, monkeypatch: pytest.MonkeyPatch
) -> None:
    from src.services.movie_night import diary

    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _last_night(db, craig, mark)
    heard: list[tuple[str, dict]] = []

    async def publish(_: AsyncSession, __: uuid.UUID, kind: str, data: dict) -> None:
        heard.append((kind, data))

    monkeypatch.setattr(diary, "publish", publish)
    await say_watched(db, session=night, user=craig, watched=True, everyone=True)
    await say_watched(db, session=night, user=craig, watched=True, everyone=True)
    await take_it_back(db, session=night, user=craig)
    await take_it_back(db, session=night, user=craig)

    assert heard == [("logged", {}), ("logged", {})]


# ---------------------------------------------------------------------------
# "What did you think?"
# ---------------------------------------------------------------------------


async def test_stars_go_on_your_own_viewing(db: AsyncSession, pushes: RecordingSender) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _last_night(db, craig, mark)
    entry = (await _answer(db, craig, night, True))["watched"]["viewing"]["id"]

    async with _as(db, craig) as client:
        rated = await client.patch(f"/api/v1/watch-log/{entry}", json={"personalRating": 4.5})
        assert rated.status_code == 200, rated.text
        assert (rated.json()["personalRating"], rated.json()["movieTitle"]) == (4.5, "Heat")
        for wrong in ({"personalRating": 4.2}, {"personalRating": 5.5}, {}):
            refused = await client.patch(f"/api/v1/watch-log/{entry}", json=wrong)
            assert refused.status_code == 422, wrong
    craigs = (await _read(db, craig, night))["watched"]["viewing"]
    assert craigs == {"id": entry, "rating": 4.5}
    assert (await _read(db, mark, night))["watched"]["viewing"]["rating"] is None, "Mark's own"

    async with _as(db, mark) as client:
        refused = await client.patch(f"/api/v1/watch-log/{entry}", json={"personalRating": 1})
    assert refused.status_code == 404

    async with _as(db, craig) as client:
        cleared = await client.patch(f"/api/v1/watch-log/{entry}", json={"personalRating": None})
        assert cleared.json()["personalRating"] is None
        await client.delete(f"/api/v1/watch-log/{entry}")
        gone = await client.patch(f"/api/v1/watch-log/{entry}", json={"personalRating": 3})
    assert gone.status_code == 404


async def test_the_list_of_nights_carries_the_answer_but_nobodys_stars(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _last_night(db, craig, mark)
    await _answer(db, craig, night, True)

    async with _as(db, craig) as client:
        listed = (await client.get("/api/v1/movie-night")).json()["items"]

    (row,) = [item for item in listed if item["id"] == str(night.id)]
    assert (row["watched"]["you"], row["watched"]["viewing"]) == (True, None)


# ---------------------------------------------------------------------------
# A settled night closes itself
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("settled", "planned", "gone", "day"),
    [
        # An evening in winter, and one in summer, when six in London is five in UTC.
        (datetime(2031, 1, 15, 21), None, datetime(2031, 1, 16, 6), date(2031, 1, 15)),
        (datetime(2031, 7, 15, 21), None, datetime(2031, 7, 16, 5), date(2031, 7, 15)),
        # Settled past midnight, it is still the night before's.
        (datetime(2031, 1, 16, 1), None, datetime(2031, 1, 16, 6), date(2031, 1, 15)),
        (datetime(2031, 1, 16, 5, 59), None, datetime(2031, 1, 16, 6), date(2031, 1, 15)),
        (datetime(2031, 1, 16, 6), None, datetime(2031, 1, 17, 6), date(2031, 1, 16)),
        # Planned for later: its own evening. Settled after it had begun: that one.
        (
            datetime(2031, 1, 13, 21),
            datetime(2031, 1, 18, 20),
            datetime(2031, 1, 19, 6),
            date(2031, 1, 18),
        ),
        (
            datetime(2031, 1, 18, 20, 30),
            datetime(2031, 1, 18, 20),
            datetime(2031, 1, 19, 6),
            date(2031, 1, 18),
        ),
        # The nights the clocks go forward (30 March) and back (26 October).
        (datetime(2031, 3, 29, 22), None, datetime(2031, 3, 30, 5), date(2031, 3, 29)),
        (datetime(2031, 3, 30, 0, 30), None, datetime(2031, 3, 30, 5), date(2031, 3, 29)),
        (datetime(2031, 10, 25, 22), None, datetime(2031, 10, 26, 6), date(2031, 10, 25)),
        (datetime(2031, 10, 26, 0, 30), None, datetime(2031, 10, 26, 6), date(2031, 10, 25)),
        (datetime(2031, 10, 26, 5, 30), None, datetime(2031, 10, 26, 6), date(2031, 10, 25)),
    ],
)
async def test_the_evening_has_gone_at_six_the_next_morning_in_london(
    db: AsyncSession, settled: datetime, planned: datetime | None, gone: datetime, day: date
) -> None:
    """Worked out twice, here for the page and in SQL for the list of nights that are due."""
    craig = await _person(db, "Craig")
    night = await _night(db, craig, planned=planned)
    night.settled_suggestion_id, night.settled_at_utc = uuid.uuid4(), settled
    await db.flush()

    assert the_evening(night) == (day, gone)
    assert await db.scalar(select(evening_gone_at).where(MovieNightSession.id == night.id)) == gone


async def test_sql_and_python_agree_on_every_hour_of_both_clock_changes(db: AsyncSession) -> None:
    craig = await _person(db, "Craig")
    night = await _night(db, craig)
    night.settled_suggestion_id = uuid.uuid4()
    for first in (datetime(2031, 3, 29, 0), datetime(2031, 10, 25, 0)):
        for half_hours in range(96):
            night.settled_at_utc = first + timedelta(minutes=30 * half_hours)
            await db.flush()
            gone = await db.scalar(select(evening_gone_at).where(MovieNightSession.id == night.id))
            assert gone == morning_after(night.settled_at_utc), night.settled_at_utc


async def test_a_settled_night_closes_by_itself_the_next_morning(
    db: AsyncSession, pushes: RecordingSender, monkeypatch: pytest.MonkeyPatch
) -> None:
    from src.services.movie_night import closing

    told: list[str] = []

    async def publish(_: AsyncSession, __: uuid.UUID, kind: str, data: dict) -> None:
        told.append(kind)

    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, (heat, _) = await _agreed(db, craig, mark)
    await settle(
        db,
        session=night,
        user=craig,
        suggestion_id=uuid.UUID(heat),
        now=datetime(2031, 1, 15, 21, 0),
    )
    monkeypatch.setattr(closing, "publish", publish)

    assert night.id not in await close_due(db, now=datetime(2031, 1, 16, 5, 59))
    assert night.id in await close_due(db, now=datetime(2031, 1, 16, 9, 0))

    night = await _reload(db, night)
    assert (night.status, night.ended_at_utc) == ("ended", datetime(2031, 1, 16, 6, 0))
    assert told == ["ended"]


async def test_a_night_with_picks_and_no_film_settled_closes_the_morning_after(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """AO1 (#434) changed this on purpose: such a night stayed open until somebody ended it. Now it
    closes at six the morning after its last vote, and asks which film it was
    (`test_movie_night_ao1.py`)."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, _ = await _agreed(db, craig, mark)

    assert night.id not in await close_due(db, now=utcnow())
    assert night.id in await close_due(db, now=utcnow() + timedelta(days=2))


async def test_a_night_that_has_closed_itself_is_on_home_only_as_a_question(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _last_night(db, craig, mark)

    home = await _home(db, craig)

    assert (home["nightInProgress"], home["nextScreening"], home["nightInvites"]) == (
        None,
        None,
        [],
    )
    assert [ask["sessionId"] for ask in home["didYouWatch"]] == [str(night.id)]
    assert (await _reload(db, night)).status == "open", "opening Home writes nothing"


# ---------------------------------------------------------------------------
# A night that starts with a film
# ---------------------------------------------------------------------------


async def test_a_night_can_start_with_a_film_on_it(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    await _phone(db, mark)
    for number in range(3):
        await _film(db, f"Dealt {number}")
    heat = await _film(db, "Heat")
    heat.title = "Heat"
    await db.flush()

    night = await _start(db, craig, mark, film={"movieId": str(heat.id)})

    row = await db.get(MovieNightSession, uuid.UUID(night["id"]))
    assert row is not None
    (first, *rest) = await _list(db, mark, row)
    assert (first["title"], first["suggestedById"], first["myVote"]) == (
        "Heat",
        str(craig.id),
        None,
    )
    assert len(rest) >= 3, "and the films the night was dealt, to pick from"
    craigs = await _list(db, craig, row)
    assert [film["myVote"] for film in craigs if film["title"] == "Heat"] == [True], "his pick"
    assert pushes.sent != []
    asked = await db.scalar(
        select(Notification.body).where(Notification.user_id == mark.id).limit(1)
    )
    assert asked == f"{len(rest) + 1} films to pick from. Tap to open it."


async def test_a_night_can_start_with_a_film_nobody_owns(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig = await _person(db, "Craig")
    tmdb_id = unique_id()

    night = await _start(db, craig, film={"tmdbId": tmdb_id, "title": "Rented Film", "year": 1999})

    card = await db.scalar(
        select(MovieNightSuggestion).where(
            MovieNightSuggestion.session_id == uuid.UUID(night["id"]),
            MovieNightSuggestion.tmdb_id == tmdb_id,
        )
    )
    assert card is not None and (card.title, card.suggested_by) == ("Rented Film", craig.id)


async def test_the_films_dealt_with_it_mind_everyone_asked(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """ "In nobody's diary" reads Mark's too, though he is asked after the films are dealt."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    genre = f"Genre {uuid.uuid4().hex[:8]}"
    seen, fresh = await _film(db, "Seen", genre=genre), await _film(db, "Fresh", genre=genre)
    heat = await _film(db, "Heat")
    await _watch(db, mark, seen)

    night = await _start(
        db,
        craig,
        mark,
        film={"movieId": str(heat.id)},
        filters={"genre": genre, "inNeitherDiary": True},
    )

    on_it = set(
        await db.scalars(
            select(MovieNightSuggestion.movie_id).where(
                MovieNightSuggestion.session_id == uuid.UUID(night["id"])
            )
        )
    )
    assert on_it == {heat.id, fresh.id}


async def test_a_film_that_cannot_go_on_starts_nothing(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    trashed = await _film(db, "Binned")
    trashed.deleted_at = utcnow()
    await db.flush()
    before = await db.scalar(select(func.count(MovieNightSession.id)))

    async with _as(db, craig) as client:
        answer = await client.post(
            "/api/v1/movie-night",
            json={"userIds": [str(mark.id)], "film": {"movieId": str(trashed.id)}},
        )
    assert answer.status_code in (404, 409, 422), answer.text
    await db.rollback()

    assert await db.scalar(select(func.count(MovieNightSession.id))) == before
    assert pushes.sent == []


async def test_a_night_cannot_be_planned_for_a_time_gone_by(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig = await _person(db, "Craig")
    async with _as(db, craig) as client:
        answer = await client.post(
            "/api/v1/movie-night",
            json={"plannedStart": f"{(utcnow() - timedelta(hours=1)).isoformat()}Z"},
        )
    assert (answer.status_code, answer.json()["detail"]) == (
        422,
        "Pick a time that is still to come",
    )


# ---------------------------------------------------------------------------
# A new time
# ---------------------------------------------------------------------------


def _soon(days: int, hour: int = 20) -> datetime:
    """That many days from now, at that hour in London, as naive UTC."""
    local = utcnow().replace(tzinfo=UTC).astimezone(LONDON) + timedelta(days=days)
    return (
        local.replace(hour=hour, minute=0, second=0, microsecond=0)
        .astimezone(UTC)
        .replace(tzinfo=None)
    )


def _called(when: datetime) -> str:
    """ "Sat 27 Dec", as a push says it."""
    local = when.replace(tzinfo=UTC).astimezone(LONDON)
    return f"{local:%a} {local.day} {local:%b}"


async def _move(db: AsyncSession, who: Profile, night: MovieNightSession, to: datetime) -> Response:
    return await _post(db, who, night, "move", {"plannedStart": f"{to.isoformat()}Z"})


async def test_whoever_started_it_moves_it_and_everyone_else_hears_once(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, (heat, alien) = await _agreed(db, craig, mark, planned=_soon(3))
    await _phone(db, mark)
    later = _soon(4)

    moved = await _move(db, craig, night, later)
    again = await _move(db, craig, night, later)

    assert moved.status_code == again.status_code == 200, moved.text
    assert moved.json()["plannedStart"] == f"{later.isoformat()}Z"
    assert (await _said_to(db, mark))[-1:] == [
        (
            f"Movie night moved to {_called(later)}",
            f"{craig.display_name} moved it to 20:00. Can you make it?",
        )
    ]
    moves = [title for title, _ in await _said_to(db, mark) if title.startswith("Movie night m")]
    assert len(moves) == 1
    assert not [t for t, _ in await _said_to(db, craig) if t.startswith("Movie night m")]
    # What they had agreed on is as it was.
    assert [film["suggestionId"] for film in moved.json()["matches"]] == [alien, heat]


async def test_only_whoever_started_it_can_move_it(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    robin = await _person(db, "Robin")
    night = await _night(db, craig, mark, planned=_soon(3))

    refused = await _move(db, mark, night, _soon(4))

    assert (refused.status_code, refused.json()["detail"]) == (
        403,
        f"Only {craig.display_name} can move it",
    )
    assert (await _move(db, robin, night, _soon(4))).status_code == 404
    assert (await _reload(db, night)).planned_start_utc == _soon(3)


async def test_it_moves_only_to_a_time_still_to_come_and_only_while_open(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark, planned=_soon(3))

    past = await _move(db, craig, night, utcnow() - timedelta(minutes=1))
    assert (past.status_code, past.json()["detail"]) == (409, "Pick a time that is still to come")

    async with _as(db, craig) as client:
        await client.post(f"/api/v1/movie-night/{night.id}/end")
    assert (await _move(db, craig, night, _soon(5))).status_code == 409


async def test_moving_it_asks_everyone_again_and_keeps_the_film(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """Sam couldn't make Friday. Craig moves it to Saturday, so Sam may be able to."""
    craig, mark, sam = await _three(db)
    night, (heat, _) = await _agreed(db, craig, mark, sam, planned=_soon(3))
    await _leave(db, sam, night)
    await _settle(db, craig, night, heat)

    moved = (await _move(db, craig, night, _soon(4))).json()

    assert _person_on(moved, sam)["cantMakeIt"] is False
    assert moved["settled"]["film"]["title"] == "Heat"
    body = f"{craig.display_name} moved it to 20:00. The film is Heat. Can you make it?"
    assert (await _said_to(db, sam))[-1] == (f"Movie night moved to {_called(_soon(4))}", body)
    assert (await _said_to(db, mark))[-1] == (f"Movie night moved to {_called(_soon(4))}", body)


async def test_a_night_with_no_time_can_be_given_one(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    await _read(db, mark, night)

    await _move(db, craig, night, _soon(2))

    screening = (await _home(db, mark))["nextScreening"]
    assert screening["sessionId"] == str(night.id)
    assert screening["plannedStart"] == f"{_soon(2).isoformat()}Z"


async def test_an_invitation_still_waiting_to_go_says_the_new_time_instead(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """Asked at half past ten, moved ten minutes later. At seven Mark gets one push, not two."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    await _quiet(db, mark)
    night = await _night(db, craig, mark, planned=datetime(2031, 1, 18, 20))
    db.add(
        Notification(
            id=uuid.uuid4(),
            user_id=mark.id,
            category="movie_night",
            status="queued",
            title=f"{craig.display_name} asked you to a movie night",
            body="Planned for 18 Jan 2031 at 20:00 GMT. 10 films to pick from. Tap to open it.",
            url=f"/movie-night/{night.id}",
            dedupe_key=night_sessions.invite_key(night.id, mark.id),
            deliver_after_utc=datetime(2031, 1, 16, 7),
            created_at_utc=datetime(2031, 1, 15, 22, 30),
        )
    )
    await _cards(db, night, craig, "Heat", "Alien")

    await move(
        db,
        session=night,
        user=craig,
        planned_start=datetime(2031, 1, 19, 19),
        now=datetime(2031, 1, 15, 22, 40),
    )

    rows = list(
        await db.scalars(
            select(Notification)
            .where(Notification.user_id == mark.id)
            .execution_options(populate_existing=True)
        )
    )
    assert [(row.status, row.body) for row in rows] == [
        ("queued", "Planned for 19 Jan 2031 at 19:00 GMT. 2 films to pick from. Tap to open it.")
    ]


async def test_what_was_waiting_to_be_said_of_the_old_time_is_not(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    late = datetime(2031, 1, 15, 22, 30)
    night, (heat,) = await _agreed(
        db, craig, mark, sam, films=("Heat",), planned=late + timedelta(days=3)
    )
    await _quiet(db, mark)
    await settle(db, session=night, user=craig, suggestion_id=uuid.UUID(heat), now=late)
    for number, day in enumerate((19, 20)):
        await move(
            db,
            session=night,
            user=craig,
            planned_start=datetime(2031, 1, day, 20),
            now=late + timedelta(minutes=number + 1),
        )

    waiting = await db.scalars(
        select(Notification.title).where(
            Notification.user_id == mark.id, Notification.status == "queued"
        )
    )
    assert sorted(set(waiting) - {"It's a match — Heat"}) == ["Movie night moved to Mon 20 Jan"]


async def test_the_page_says_whether_they_know_the_new_time(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night = await _night(db, craig, mark, sam, planned=_soon(3))
    await _read(db, mark, night)
    await _read(db, sam, night)
    await _phone(db, mark)

    craigs = (await _move(db, craig, night, _soon(4))).json()

    marks, sams = _told(craigs, mark), _told(craigs, sam)
    assert marks is not None and marks["state"] == "told"
    assert sams == {"state": "notTold", "at": None, "why": "noPhone"}
    # Sam opens it, so knows; and from then it says what Sam has picked, as it always has.
    await _read(db, sam, night)
    assert _told(await _read(db, craig, night), sam) is None


# ---------------------------------------------------------------------------
# Ending one for everyone
# ---------------------------------------------------------------------------


async def test_calling_off_a_planned_night_tells_everyone_who_could_make_it(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """A cancelled cinema trip tells everybody; a movie night used to vanish without a word."""
    craig, mark, sam = await _three(db)
    robin = await _person(db, "Robin")
    night, (heat, _) = await _agreed(db, craig, mark, sam, robin, planned=_soon(3))
    await _leave(db, robin, night)
    await _settle(db, craig, night, heat)
    phone = await _phone(db, mark)
    pushes.sent.clear()

    # Anybody on it can, not only whoever started it.
    over = await _say(db, sam, night, "end", {})
    await _say(db, craig, night, "end", {})

    assert over["status"] == "ended"
    off = (
        f"{sam.display_name} called off movie night",
        f"It was planned for {_called(_soon(3))} at 20:00. The film was Heat.",
    )
    assert [said for said in await _said_to(db, mark) if said == off] == [off]
    assert (await _said_to(db, craig))[-1] == off
    assert off not in await _said_to(db, sam), "Sam's own tap"
    assert off not in await _said_to(db, robin), "Robin couldn't make it"
    assert pushes.sent == [phone]


async def test_ending_a_night_whose_time_has_come_or_that_had_none_is_no_news(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    for planned in (None, utcnow() - timedelta(minutes=5)):
        night, _ = await _agreed(db, craig, mark, planned=planned)

        await _say(db, craig, night, "end", {})

    assert not [title for title, _ in await _said_to(db, mark) if "called off" in title]


async def test_an_invitation_still_waiting_to_go_is_not_sent_once_the_night_is_over(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """Asked at half past ten, called off ten minutes later. At seven Mark's phone used to say
    "Craig asked you to a movie night", and it opened one that was over."""
    craig, mark, sam = await _three(db)
    night = await _night(db, craig, mark, sam, planned=datetime(2031, 1, 18, 20))
    asked_at = datetime(2031, 1, 15, 22, 30)
    for person, sent_at in ((mark, None), (sam, asked_at)):
        db.add(
            Notification(
                id=uuid.uuid4(),
                user_id=person.id,
                category="movie_night",
                status="sent" if sent_at else "queued",
                title=f"{craig.display_name} asked you to a movie night",
                body="Planned for 18 Jan 2031 at 20:00 GMT. Tap to open it.",
                url=f"/movie-night/{night.id}",
                dedupe_key=night_sessions.invite_key(night.id, person.id),
                deliver_after_utc=None if sent_at else datetime(2031, 1, 16, 7),
                sent_at_utc=sent_at,
                delivered_count=1 if sent_at else 0,
                created_at_utc=asked_at,
            )
        )
    await db.flush()

    await end(db, session=night, user=craig, now=datetime(2031, 1, 15, 22, 40))

    async def said(who: Profile) -> list[tuple[str, str | None]]:
        rows = await db.scalars(
            select(Notification)
            .where(Notification.user_id == who.id)
            .order_by(Notification.created_at_utc)
            .execution_options(populate_existing=True)
        )
        return [(row.title, row.suppressed_reason) for row in rows]

    asked = f"{craig.display_name} asked you to a movie night"
    assert await said(mark) == [(asked, "withdrawn")], "Mark never knew there was one"
    assert [title for title, _ in await said(sam)] == [
        asked,
        f"{craig.display_name} called off movie night",
    ]


# ---------------------------------------------------------------------------
# The day's reminder
# ---------------------------------------------------------------------------

MORNING = datetime(2031, 1, 18, 8, 0)
TONIGHT = datetime(2031, 1, 18, 20, 0)


async def _planned(
    db: AsyncSession, *people: Profile, planned: datetime = TONIGHT, **more: object
) -> MovieNightSession:
    """A night planned days ago, joined in the order given."""
    created = more.pop("created", datetime(2031, 1, 14, 19, 0))
    night = await _night(db, *people, planned=planned, created=created, **more)  # type: ignore[arg-type]
    for place, person in enumerate(people):
        await db.execute(
            update(MovieNightParticipant)
            .where(
                MovieNightParticipant.session_id == night.id,
                MovieNightParticipant.user_id == person.id,
            )
            .values(joined_at_utc=created + timedelta(seconds=place))
        )
    return night


async def test_a_planned_night_is_mentioned_on_its_morning(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    robin = await _person(db, "Robin")
    night = await _planned(db, craig, mark, sam, robin)
    await _read(db, mark, night)
    await _leave(db, robin, night)

    first = await remind_planned(db, MORNING)
    again = await remind_planned(db, MORNING + timedelta(minutes=5))

    assert (first, again) == ((1, 3), (0, 0))
    craigs = f"20:00, with {mark.display_name} and {sam.display_name}. "
    assert (await _said_to(db, craig))[-1] == (
        "Movie night tonight",
        f"{craigs}No film settled on yet. Tap to pick.",
    )
    sams = f"20:00, with {craig.display_name} and {mark.display_name}. "
    assert (await _said_to(db, sam))[-1] == (
        "Movie night tonight",
        f"{sams}Tap to pick films, or to say you can't make it.",
    )
    assert [title for title, _ in await _said_to(db, robin)] == [], "Robin can't make it"


async def test_the_reminder_names_the_film_once_one_is_settled_on(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    matinee = datetime(2031, 1, 18, 14, 30)
    night, (heat,) = await _agreed(
        db, craig, mark, films=("Heat",), planned=matinee, created=datetime(2031, 1, 14, 19)
    )
    await settle(
        db,
        session=night,
        user=craig,
        suggestion_id=uuid.UUID(heat),
        now=datetime(2031, 1, 15, 20),
    )

    await remind_planned(db, MORNING)

    assert (await _said_to(db, mark))[-1] == (
        "Movie night today",
        f"14:30, with {craig.display_name}. The film is Heat.",
    )


async def test_which_nights_are_not_mentioned(db: AsyncSession, pushes: RecordingSender) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    await _planned(db, craig, mark, planned=TONIGHT + timedelta(days=1))
    await _planned(db, craig, mark, planned=MORNING - timedelta(hours=1))
    # Started today: everyone on it has just been asked.
    await _planned(db, craig, mark, created=MORNING - timedelta(hours=1))
    await _planned(db, craig, mark, planned=None)  # type: ignore[arg-type]
    over = await _planned(db, craig, mark)
    over.status, over.ended_at_utc = "ended", MORNING - timedelta(days=1)
    await db.flush()

    assert await remind_planned(db, MORNING) == (0, 0)


async def test_a_night_moved_to_today_is_not_mentioned_twice_in_a_morning(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _planned(db, craig, mark, planned=TONIGHT + timedelta(days=2))
    await move(
        db,
        session=night,
        user=craig,
        planned_start=TONIGHT,
        now=MORNING - timedelta(minutes=30),
    )

    assert await remind_planned(db, MORNING) == (1, 1), "only Craig, who moved it"
    assert [title for title, _ in await _said_to(db, mark)] == ["Movie night moved to tonight"]


async def test_a_night_moved_on_after_its_reminder_is_mentioned_again_on_its_new_day(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _planned(db, craig, mark)
    await remind_planned(db, MORNING)
    await move(
        db,
        session=night,
        user=craig,
        planned_start=TONIGHT + timedelta(days=1),
        now=MORNING + timedelta(hours=2),
    )

    assert await remind_planned(db, MORNING + timedelta(days=1)) == (1, 2)


async def test_the_reminder_pass_counts_movie_nights(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """Queued by the 08:00 job, beside the cinema trips, for whatever day it runs on."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    await _planned(db, craig, mark)

    summary = await run_reminders(db, now=MORNING)
    again = await run_reminders(db, now=MORNING)

    assert (summary.movie_nights, again.movie_nights, again.queued) == (1, 0, 0)
    assert summary.queued >= 2
