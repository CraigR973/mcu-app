"""AO1 (#434): a night with picks that nobody settles.

**What this proves:** such a night closes by itself at six the morning after its evening (its
planned start, or its last vote if that came later), and Home stops showing it as in progress; the
night's only match is its film by rule, and "Did you watch it?" follows as for a settled night;
with several matches, or none, the morning after asks which film it was, from the films everyone
picked or else the three most picked, with "None of these"; a film already in somebody's diary
that evening is their answer; choosing a film settles the night on it, and taking back the last
answer takes the film back too; and migration 091 holds a late film only with a film.

Two people answering at the same instant need two transactions, so that case is in
`test_movie_night_concurrency.py`.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta

import pytest
from sqlalchemy import select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.clock import utcnow
from src.models.movie import Movie
from src.models.movie_night import MovieNightSession, MovieNightSuggestion, MovieNightVote
from src.models.profile import Profile
from src.models.watch_log import WatchLog
from src.services.movie_night.closing import close_due
from src.services.movie_night.diary import film_row, london_day
from src.services.movie_night.sessions import morning_after
from tests.test_cinema_trips import _migration, _run
from tests.test_movie_night_ae10 import _night, _reload, _watch
from tests.test_movie_night_al2 import _read
from tests.test_movie_night_al2 import _tmdb as _tmdb
from tests.test_movie_night_al3 import _home
from tests.test_movie_night_al4 import _cards, _leave, _pick, _post, _say, _three
from tests.test_movie_night_send import RecordingSender, _person
from tests.test_movie_night_send import _clear_overrides as _clear_overrides
from tests.test_movie_night_send import db as db
from tests.test_movie_night_send import pushes as pushes

LAST_NIGHT = timedelta(hours=26)


async def _picked(
    db: AsyncSession,
    picks: dict[Profile, tuple[str, ...]],
    *,
    films: tuple[str, ...] = ("Heat", "Alien"),
    ago: timedelta = LAST_NIGHT,
    cant: tuple[Profile, ...] = (),
    planned: datetime | None = None,
) -> tuple[MovieNightSession, dict[str, str]]:
    """A night on which each person picked those of ``films``, nobody settled, and the last vote
    was ``ago``. ``cant`` were on it and then couldn't make it."""
    people = list(picks)
    night = await _night(db, *people, *cant, planned=planned)
    cards = dict(zip(films, await _cards(db, night, people[0], *films), strict=True))
    for person, titles in picks.items():
        if titles:
            await _pick(db, person, night, *(cards[title] for title in titles))
    for person in cant:
        await _leave(db, person, night)
    await _voted_at(db, night, utcnow() - ago)
    return night, cards


async def _voted_at(db: AsyncSession, night: MovieNightSession, at: datetime) -> None:
    """Every vote on the night was cast at ``at``, and the night started an hour before."""
    await db.execute(
        update(MovieNightVote)
        .where(MovieNightVote.session_id == night.id)
        .values(created_at_utc=at)
    )
    await db.execute(
        update(MovieNightSession)
        .where(MovieNightSession.id == night.id)
        .values(created_at=at - timedelta(hours=1))
    )
    await db.flush()


def _evening(ago: timedelta = LAST_NIGHT) -> date:
    return london_day(morning_after(utcnow() - ago)) - timedelta(days=1)


async def _asks(db: AsyncSession, who: Profile) -> list[dict]:
    return list((await _home(db, who))["didYouWatch"])


async def _answer(
    db: AsyncSession,
    who: Profile,
    night: MovieNightSession,
    watched: bool | None,
    *,
    everyone: bool = True,
    film: str | None = None,
) -> dict:
    return await _say(
        db, who, night, "log", {"watched": watched, "everyone": everyone, "suggestionId": film}
    )


async def _refused(db: AsyncSession, who: Profile, night: MovieNightSession, body: dict) -> tuple:
    answer = await _post(db, who, night, "log", body)
    return answer.status_code, answer.json()["detail"]


async def _viewings(db: AsyncSession, night: MovieNightSession, card: str) -> dict[uuid.UUID, date]:
    """Each person's viewing of a card's film not in the Trash, by its date."""
    suggestion = await db.get(MovieNightSuggestion, uuid.UUID(card))
    assert suggestion is not None
    movie = await film_row(db, suggestion)
    assert movie is not None
    rows = await db.scalars(
        select(WatchLog)
        .where(WatchLog.movie_id == movie.id, WatchLog.deleted_at.is_(None))
        .execution_options(populate_existing=True)
    )
    return {row.user_id: row.watched_at for row in rows}


async def _movie(db: AsyncSession, card: str) -> Movie:
    suggestion = await db.get(MovieNightSuggestion, uuid.UUID(card))
    assert suggestion is not None
    movie = await film_row(db, suggestion)
    assert movie is not None
    return movie


def _titles(choices: list[dict]) -> list[str]:
    return [choice["title"] for choice in choices]


# ---------------------------------------------------------------------------
# It closes by itself
# ---------------------------------------------------------------------------


async def test_a_night_with_picks_closes_at_six_the_morning_after_its_last_vote(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, _ = await _picked(db, {craig: ("Heat",), mark: ("Alien",)})
    # In winter London is on UTC; in summer an hour ahead, so six there is five here.
    await _voted_at(db, night, datetime(2031, 1, 15, 21, 0))

    assert night.id not in await close_due(db, now=datetime(2031, 1, 16, 5, 59))
    assert night.id in await close_due(db, now=datetime(2031, 1, 16, 9, 0))
    closed = await _reload(db, night)
    assert (closed.status, closed.ended_at_utc) == ("ended", datetime(2031, 1, 16, 6, 0))
    assert closed.settled_suggestion_id is None, "closing settles nothing"

    summer, _ = await _picked(db, {craig: ("Heat",), mark: ("Alien",)})
    await _voted_at(db, summer, datetime(2031, 6, 15, 23, 30))
    assert summer.id not in await close_due(db, now=datetime(2031, 6, 16, 4, 59))
    assert summer.id in await close_due(db, now=datetime(2031, 6, 16, 5, 0))
    assert (await _reload(db, summer)).ended_at_utc == datetime(2031, 6, 16, 5, 0)


async def test_it_closes_at_six_on_the_mornings_the_clocks_change(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    # The clocks go forward at 01:00 UTC on Sun 30 Mar 2031: six that morning is 05:00 UTC.
    spring, _ = await _picked(db, {craig: ("Heat",), mark: ("Alien",)})
    await _voted_at(db, spring, datetime(2031, 3, 29, 21, 0))
    assert spring.id not in await close_due(db, now=datetime(2031, 3, 30, 4, 59))
    assert spring.id in await close_due(db, now=datetime(2031, 3, 30, 5, 0))
    assert (await _reload(db, spring)).ended_at_utc == datetime(2031, 3, 30, 5, 0)

    # They go back at 01:00 UTC on Sun 26 Oct 2031: an evening on summer time, six on winter's.
    autumn, _ = await _picked(db, {craig: ("Heat",), mark: ("Alien",)})
    await _voted_at(db, autumn, datetime(2031, 10, 25, 20, 0))
    assert autumn.id not in await close_due(db, now=datetime(2031, 10, 26, 5, 59))
    assert autumn.id in await close_due(db, now=datetime(2031, 10, 26, 6, 0))
    assert (await _reload(db, autumn)).ended_at_utc == datetime(2031, 10, 26, 6, 0)


async def test_a_planned_night_with_picks_closes_the_morning_after_its_planned_evening(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, _ = await _picked(
        db, {craig: ("Heat",), mark: ("Heat",)}, planned=datetime(2031, 1, 20, 19, 0)
    )
    await _voted_at(db, night, datetime(2031, 1, 14, 12, 0))

    assert night.id not in await close_due(db, now=datetime(2031, 1, 18, 12, 0)), (
        "not two days after its picks: it has an evening still to come"
    )
    assert night.id not in await close_due(db, now=datetime(2031, 1, 21, 5, 59))
    assert night.id in await close_due(db, now=datetime(2031, 1, 21, 6, 0))


async def test_home_stops_showing_it_in_progress_once_its_evening_has_gone(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, _ = await _picked(db, {craig: ("Heat", "Alien"), mark: ("Heat", "Alien")})

    home = await _home(db, craig)

    assert home["nightInProgress"] is None
    assert [ask["sessionId"] for ask in home["didYouWatch"]] == [str(night.id)]
    assert (await _reload(db, night)).status == "open", "opening Home writes nothing"


# ---------------------------------------------------------------------------
# What it asks
# ---------------------------------------------------------------------------


async def test_the_only_match_is_the_film_by_rule(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, cards = await _picked(db, {craig: ("Heat", "Alien"), mark: ("Heat",)})

    (ask,) = await _asks(db, craig)
    assert (ask["title"], ask["day"], ask["withNames"]) == (
        "Heat",
        _evening().isoformat(),
        [mark.display_name],
    )
    assert _titles(ask["choices"]) == ["Heat"]
    craigs = (await _read(db, craig, night))["watched"]
    assert (craigs["asked"], craigs["byRule"], _titles(craigs["choices"])) == (True, True, ["Heat"])

    # "Yes, log it for us both", with no film named: there is only the one.
    said = await _answer(db, craig, night, True)

    assert said["settled"]["film"]["title"] == "Heat"
    assert said["settled"]["by"] is None, "nobody chose it"
    assert said["watched"]["byRule"] is True
    assert said["watched"]["choices"] == []
    assert await _viewings(db, night, cards["Heat"]) == {
        craig.id: _evening(),
        mark.id: _evening(),
    }
    assert await _asks(db, mark) == []


async def test_several_matches_ask_which_one(db: AsyncSession, pushes: RecordingSender) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, cards = await _picked(db, {craig: ("Heat", "Alien"), mark: ("Heat", "Alien")})

    (ask,) = await _asks(db, mark)
    assert sorted(_titles(ask["choices"])) == ["Alien", "Heat"]
    assert ask["movieId"] is None
    assert sorted(ask["title"].split(" or ")) == ["Alien", "Heat"]
    assert (await _read(db, mark, night))["watched"]["byRule"] is False
    assert await _refused(db, mark, night, {"watched": True}) == (409, "Say which film you watched")

    said = await _answer(db, mark, night, True, film=cards["Alien"])

    assert said["settled"]["film"]["title"] == "Alien"
    assert said["settled"]["by"] == {"id": str(mark.id), "displayName": mark.display_name}
    assert await _viewings(db, night, cards["Alien"]) == {
        craig.id: _evening(),
        mark.id: _evening(),
    }
    assert await _viewings(db, night, cards["Heat"]) == {}
    assert await _asks(db, craig) == []
    settled = await _reload(db, night)
    assert settled.settled_at_utc is not None and settled.settled_late_at_utc is not None
    assert london_day(morning_after(settled.settled_at_utc)) - timedelta(days=1) == _evening(), (
        "settled as of its evening, so the viewing and the question keep that day"
    )


async def test_with_no_match_it_asks_about_the_three_most_picked(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night, cards = await _picked(
        db,
        {craig: ("Heat", "Alien"), mark: ("Alien", "Brazil"), sam: ("Brazil", "Dune", "Heat")},
        films=("Heat", "Alien", "Brazil", "Dune"),
    )

    (ask,) = await _asks(db, sam)

    assert sorted(_titles(ask["choices"])) == ["Alien", "Brazil", "Heat"], "Dune had one pick"
    assert await _refused(db, sam, night, {"watched": True, "suggestionId": cards["Dune"]}) == (
        409,
        "That film is not one of the night's",
    )


async def test_none_of_these_speaks_for_everyone_and_can_be_taken_back(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, cards = await _picked(db, {craig: ("Heat", "Alien"), mark: ("Heat", "Alien")})

    said = await _answer(db, craig, night, False)

    assert (said["watched"]["you"], said["watched"]["canUndo"], said["watched"]["asked"]) == (
        False,
        True,
        False,
    )
    assert said["settled"] is None, "it settles no film"
    assert await _asks(db, mark) == []
    marks = (await _read(db, mark, night))["watched"]
    assert (marks["you"], marks["canUndo"]) == (False, True), "Mark can take back what was said"
    assert await _refused(db, mark, night, {"watched": True, "suggestionId": cards["Heat"]}) == (
        409,
        f"{craig.display_name} has already said you didn't watch it",
    )

    await _answer(db, craig, night, None)

    assert [ask["sessionId"] for ask in await _asks(db, mark)] == [str(night.id)]


async def test_a_film_already_in_somebodys_diary_is_their_answer(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, cards = await _picked(db, {craig: ("Heat", "Alien"), mark: ("Heat", "Alien")})
    await _watch(db, mark, await _movie(db, cards["Alien"]), day=_evening())

    assert await _asks(db, mark) == [], "Letterboxd has said which"
    (ask,) = await _asks(db, craig)
    assert ask["watchedNames"] == [mark.display_name]

    await _answer(db, craig, night, True, film=cards["Heat"])

    assert await _viewings(db, night, cards["Heat"]) == {craig.id: _evening()}, (
        "Mark watched Alien, so Heat is not logged for him"
    )


async def test_somebody_who_couldnt_make_it_is_not_asked(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night, _ = await _picked(db, {craig: ("Heat", "Alien"), mark: ("Heat", "Alien")}, cant=(sam,))

    assert await _asks(db, sam) == []
    assert (await _read(db, sam, night))["watched"]["asked"] is False
    assert [ask["withNames"] for ask in await _asks(db, craig)] == [[mark.display_name]]


async def test_nothing_is_asked_before_its_evening_has_gone_or_after_a_week_on_home(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    later, _ = await _picked(
        db,
        {craig: ("Heat", "Alien"), mark: ("Heat", "Alien")},
        planned=utcnow() + timedelta(days=2),
    )
    old, _ = await _picked(
        db, {craig: ("Heat", "Alien"), mark: ("Heat", "Alien")}, ago=timedelta(days=9)
    )

    assert await _asks(db, craig) == []
    assert (await _read(db, craig, later))["watched"] is None
    assert await _refused(db, craig, later, {"watched": False}) == (
        409,
        "Nobody settled on a film for that night",
    )
    assert (await _read(db, craig, old))["watched"]["asked"] is True, "its own page goes on asking"


# ---------------------------------------------------------------------------
# Taking it back
# ---------------------------------------------------------------------------


async def test_taking_back_the_last_answer_takes_the_film_back(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, cards = await _picked(db, {craig: ("Heat", "Alien"), mark: ("Heat", "Alien")})
    await _answer(db, craig, night, True, film=cards["Alien"])

    said = await _answer(db, craig, night, None)

    assert said["settled"] is None
    assert sorted(_titles(said["watched"]["choices"])) == ["Alien", "Heat"]
    assert said["watched"]["asked"] is True
    assert await _viewings(db, night, cards["Alien"]) == {}
    back = await _reload(db, night)
    assert (back.settled_by, back.settled_late_at_utc, back.status) == (None, None, "ended")
    assert [ask["sessionId"] for ask in await _asks(db, mark)] == [str(night.id)]


async def test_the_film_stays_once_somebody_else_has_answered_for_it(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, cards = await _picked(db, {craig: ("Heat", "Alien"), mark: ("Heat", "Alien")})
    await _answer(db, craig, night, True, everyone=False, film=cards["Alien"])
    (marks,) = await _asks(db, mark)
    assert (marks["title"], marks["choices"]) == ("Alien", []), "Alien is the night's film now"
    await _answer(db, mark, night, True, everyone=False)

    said = await _answer(db, craig, night, None)

    assert said["settled"]["film"]["title"] == "Alien"
    assert await _viewings(db, night, cards["Alien"]) == {mark.id: _evening()}
    assert await _refused(db, craig, night, {"watched": True, "suggestionId": cards["Heat"]}) == (
        409,
        "Somebody has already said which film it was",
    )


async def test_a_night_settled_while_it_was_open_keeps_its_film_on_undo(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """AL5's rule, unchanged: Undo takes back the answer, never a film settled on the night."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, cards = await _picked(db, {craig: ("Heat", "Alien"), mark: ("Heat", "Alien")})
    await db.execute(
        update(MovieNightSession)
        .where(MovieNightSession.id == night.id)
        .values(
            settled_suggestion_id=uuid.UUID(cards["Heat"]),
            matched_suggestion_id=uuid.UUID(cards["Heat"]),
            settled_at_utc=utcnow() - LAST_NIGHT,
            settled_by=craig.id,
        )
    )
    await _answer(db, craig, night, True)

    said = await _answer(db, craig, night, None)

    assert said["settled"]["film"]["title"] == "Heat"
    assert said["watched"]["asked"] is True


# ---------------------------------------------------------------------------
# Migration 091
# ---------------------------------------------------------------------------


async def test_a_late_film_needs_a_film(db: AsyncSession, pushes: RecordingSender) -> None:
    craig = await _person(db, "Craig")
    night = await _night(db, craig)
    with pytest.raises(IntegrityError):
        async with db.begin_nested():
            await db.execute(
                text("UPDATE movie_night_sessions SET settled_late_at_utc = now() WHERE id = :id"),
                {"id": night.id},
            )


async def test_091_round_trips(db_conn: AsyncConnection) -> None:
    migration = _migration("091_night_settled_late.py")

    await db_conn.run_sync(_run(migration.downgrade))
    assert "settled_late_at_utc" not in await _columns(db_conn)
    await db_conn.run_sync(_run(migration.upgrade))
    assert "settled_late_at_utc" in await _columns(db_conn)


async def _columns(db_conn: AsyncConnection) -> set[str]:
    return set(
        (
            await db_conn.execute(
                text(
                    "SELECT column_name FROM information_schema.columns"
                    " WHERE table_name = 'movie_night_sessions'"
                )
            )
        )
        .scalars()
        .all()
    )
