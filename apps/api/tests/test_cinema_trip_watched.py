"""AN2 (#430): "Did you watch it?" after a cinema trip, by a night's rules (AL5, #427).

The same world as AC5's tests (`test_cinema_trips.py`): real Postgres, Wild Horse Nine at ODEON
Glasgow Quay on Mon 9 Nov 2026 at 20:10, proposed at 08:00 that morning. The question is asked from
06:00 London on Tue 10 Nov (GMT, so 06:00 UTC). Each request acts as one person.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest
from httpx import Response
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.models.cinema_trip import CinemaTrip, CinemaTripWatch
from src.models.movie import Movie
from src.models.profile import Profile
from src.models.watch_log import WatchLog
from src.routers import cinema_trips as trips_router
from src.routers import needs_you as needs_you_router
from tests.test_cinema_trips import (
    MON,
    WHN,
    Call,
    Programme,
    _migration,
    _run,
    answer,
    propose,
)
from tests.test_cinema_trips import alex as alex
from tests.test_cinema_trips import as_ as as_
from tests.test_cinema_trips import clock as clock
from tests.test_cinema_trips import craig as craig
from tests.test_cinema_trips import db as db
from tests.test_cinema_trips import mark as mark
from tests.test_cinema_trips import programme as programme
from tests.test_cinema_trips import sam as sam

#: Six the morning after the Monday showing, when it is first asked.
MORNING = datetime(2026, 11, 10, 6, 0)


@pytest.fixture
def at(monkeypatch: pytest.MonkeyPatch) -> Any:
    """``at(when)``: the clock every request reads from now on."""

    def move(when: datetime) -> None:
        for module in (trips_router, needs_you_router):
            monkeypatch.setattr(module, "utcnow", lambda: when)

    return move


async def say(
    as_: Call, who: Profile, trip: dict[str, Any], watched: bool | None, *, everyone: bool = True
) -> Response:
    return await as_(
        who,
        "post",
        f"/cinema-trips/{trip['id']}/watched",
        {"watched": watched, "everyone": everyone},
    )


async def asked(as_: Call, who: Profile) -> list[dict[str, Any]]:
    response = await as_(who, "get", "/needs-you")
    assert response.status_code == 200, response.text
    return list(response.json()["tripDidYouWatch"])


async def page(as_: Call, who: Profile, trip: dict[str, Any]) -> dict[str, Any] | None:
    response = await as_(who, "get", f"/cinema-trips/{trip['id']}")
    assert response.status_code == 200, response.text
    watched: dict[str, Any] | None = response.json()["watched"]
    return watched


async def diary(db: AsyncSession, who: Profile) -> list[WatchLog]:
    return list(
        (
            await db.scalars(
                select(WatchLog)
                .where(WatchLog.user_id == who.id)
                .order_by(WatchLog.created_at, WatchLog.id)
                .execution_options(populate_existing=True)
            )
        ).all()
    )


async def going_trip(
    as_: Call, programme: Programme, craig: Profile, *going: Profile, also: tuple[Profile, ...] = ()
) -> dict[str, Any]:
    """Craig's Monday trip, with each of ``going`` replying Going and ``also`` asked."""
    trip = await propose(as_, craig, programme.monday, *going, *also)
    for person in going:
        assert (await answer(as_, person, trip, "going")).status_code == 200
    return trip


async def film(db: AsyncSession, *, trashed: bool = False) -> Movie:
    movie = Movie(
        id=uuid.uuid4(),
        tmdb_id=WHN,
        title="Wild Horse Nine",
        original_title="Wild Horse Nine",
        media_type="film",
        deleted_at=MORNING if trashed else None,
    )
    db.add(movie)
    await db.flush()
    return movie


async def viewing(db: AsyncSession, movie: Movie, who: Profile, on: date) -> WatchLog:
    seen = WatchLog(id=uuid.uuid4(), movie_id=movie.id, user_id=who.id, watched_at=on, tmdb_id=WHN)
    db.add(seen)
    await db.flush()
    return seen


# ---------------------------------------------------------------------------
# Who is asked, and when
# ---------------------------------------------------------------------------


async def test_asked_from_six_the_morning_after_of_everyone_going_for_a_week(
    at: Any,
    as_: Call,
    programme: Programme,
    craig: Profile,
    mark: Profile,
    alex: Profile,
    sam: Profile,
) -> None:
    trip = await going_trip(as_, programme, craig, mark, also=(alex, sam))
    assert (await answer(as_, alex, trip, "notGoing")).status_code == 200
    at(MORNING - timedelta(minutes=1))
    assert await asked(as_, craig) == []
    assert await page(as_, craig, trip) is None
    at(MORNING)
    [ask] = await asked(as_, craig)
    assert ask == {
        "tripId": trip["id"],
        "movieId": None,
        "title": "Wild Horse Nine",
        "posterPath": f"/{WHN}.jpg",
        "day": "2026-11-09",
        "plannedStart": "2026-11-09T20:10:00Z",
        "venueName": "ODEON Glasgow Quay",
        "withNames": [mark.display_name],
        "watchedNames": [],
        "justYou": False,
    }
    [for_mark] = await asked(as_, mark)
    assert for_mark["withNames"] == [craig.display_name]
    # Not of somebody who can't make it, or who never said.
    assert await asked(as_, alex) == []
    assert await asked(as_, sam) == []
    on_page = await page(as_, alex, trip)
    assert on_page is not None and on_page["asked"] is False and on_page["you"] is None
    # Home asks for a week; the trip's own page for as long as nobody has said.
    at(MORNING + timedelta(days=7) - timedelta(minutes=1))
    assert len(await asked(as_, craig)) == 1
    at(MORNING + timedelta(days=7))
    assert await asked(as_, craig) == []
    on_page = await page(as_, craig, trip)
    assert on_page is not None and on_page["asked"] is True and on_page["justYou"] is False


async def test_it_cannot_be_answered_before_the_morning_after_or_by_anyone_not_going(
    at: Any,
    as_: Call,
    programme: Programme,
    craig: Profile,
    mark: Profile,
    alex: Profile,
    sam: Profile,
) -> None:
    trip = await going_trip(as_, programme, craig, mark, also=(alex,))
    at(MORNING - timedelta(minutes=1))
    early = await say(as_, craig, trip, True)
    assert early.status_code == 409
    assert early.json()["detail"] == "You can say from the morning after the showing"
    at(MORNING)
    not_going = await say(as_, alex, trip, True)
    assert not_going.status_code == 409
    assert not_going.json()["detail"] == "Only somebody who was going can say"
    assert (await say(as_, sam, trip, True)).status_code == 404


async def test_a_cancelled_trip_is_not_asked(
    at: Any, as_: Call, programme: Programme, craig: Profile, mark: Profile
) -> None:
    trip = await going_trip(as_, programme, craig, mark)
    assert (await as_(craig, "post", f"/cinema-trips/{trip['id']}/cancel")).status_code == 200
    at(MORNING)
    assert await asked(as_, craig) == []
    assert await asked(as_, mark) == []
    assert await page(as_, mark, trip) is None
    refused = await say(as_, craig, trip, True)
    assert refused.status_code == 409 and refused.json()["detail"] == "That trip was cancelled"


async def test_a_listing_with_no_film_is_not_asked_and_a_film_in_the_archive_is(
    at: Any, db: AsyncSession, as_: Call, programme: Programme, craig: Profile, mark: Profile
) -> None:
    trip = await going_trip(as_, programme, craig, mark)
    await db.execute(
        update(CinemaTrip)
        .where(CinemaTrip.id == uuid.UUID(trip["id"]))
        .values(film_key=f"listing-{uuid.uuid4()}")
    )
    at(MORNING)
    assert await asked(as_, craig) == []
    assert await page(as_, craig, trip) is None
    refused = await say(as_, craig, trip, True)
    assert refused.json()["detail"] == "That showing has no film to log"
    # A film the archive has, by its own id (one with no TMDB id).
    movie = Movie(id=uuid.uuid4(), title="Home Movie", original_title="Home Movie")
    db.add(movie)
    await db.execute(
        update(CinemaTrip)
        .where(CinemaTrip.id == uuid.UUID(trip["id"]))
        .values(film_key=f"movie-{movie.id}")
    )
    [ask] = await asked(as_, craig)
    assert ask["movieId"] == str(movie.id)
    assert (await say(as_, craig, trip, True, everyone=False)).status_code == 200
    [logged] = await diary(db, craig)
    assert logged.movie_id == movie.id and logged.tmdb_id is None


async def test_somebody_whose_diary_already_has_it_that_day_is_not_asked(
    at: Any, db: AsyncSession, as_: Call, programme: Programme, craig: Profile, mark: Profile
) -> None:
    trip = await going_trip(as_, programme, craig, mark)
    movie = await film(db)
    # Letterboxd brought Mark's in first, dated the day after (within a day still counts).
    await viewing(db, movie, mark, MON + timedelta(days=1))
    at(MORNING)
    assert await asked(as_, mark) == []
    [ask] = await asked(as_, craig)
    assert ask["watchedNames"] == [mark.display_name] and ask["justYou"] is True
    assert ask["movieId"] == str(movie.id)
    on_page = await page(as_, mark, trip)
    assert on_page is not None and on_page["you"] is True and on_page["asked"] is False


# ---------------------------------------------------------------------------
# The answers
# ---------------------------------------------------------------------------


async def test_yes_for_everyone_logs_each_diary_on_the_showing_day_with_a_film_row_made(
    at: Any,
    db: AsyncSession,
    as_: Call,
    programme: Programme,
    craig: Profile,
    mark: Profile,
    alex: Profile,
) -> None:
    trip = await going_trip(as_, programme, craig, mark, alex)
    # Answered days later, still dated the showing.
    at(MORNING + timedelta(days=2))
    done = await say(as_, craig, trip, True)
    assert done.status_code == 200, done.text
    said = done.json()["watched"]
    assert said["you"] is True and said["asked"] is False and said["canUndo"] is True
    assert [p["displayName"] for p in said["by"]] == [p.display_name for p in (craig, alex, mark)]
    assert said["viewing"] is not None and said["viewing"]["rating"] is None
    movie = (await db.scalars(select(Movie).where(Movie.tmdb_id == WHN))).one()
    assert movie.title == "Wild Horse Nine" and movie.media_type == "film"
    assert movie.poster_path == f"/{WHN}.jpg"
    for person in (craig, mark, alex):
        [logged] = await diary(db, person)
        assert logged.movie_id == movie.id and logged.watched_at == MON
        assert logged.is_rewatch is False and logged.tmdb_id == WHN
    # Nobody else is asked; Mark reads it as said for him, and can take it back for himself.
    assert await asked(as_, mark) == []
    on_page = await page(as_, mark, trip)
    assert on_page is not None
    assert on_page["you"] is True and on_page["canUndo"] is True and on_page["asked"] is False
    # The same answer again is a retry, and writes nothing more.
    assert (await say(as_, mark, trip, True)).status_code == 200
    assert len(await diary(db, mark)) == 1


async def test_a_viewing_is_a_rewatch_for_somebody_who_has_seen_it_before(
    at: Any, db: AsyncSession, as_: Call, programme: Programme, craig: Profile, mark: Profile
) -> None:
    trip = await going_trip(as_, programme, craig, mark)
    movie = await film(db)
    await viewing(db, movie, mark, date(2025, 3, 1))
    at(MORNING)
    assert (await say(as_, craig, trip, True)).status_code == 200
    [first] = await diary(db, craig)
    assert first.is_rewatch is False
    rewatch = [row for row in await diary(db, mark) if row.watched_at == MON]
    assert [row.is_rewatch for row in rewatch] == [True]


async def test_the_first_answer_stands_and_a_contrary_one_is_refused_in_words(
    at: Any, as_: Call, programme: Programme, craig: Profile, mark: Profile
) -> None:
    trip = await going_trip(as_, programme, craig, mark)
    at(MORNING)
    assert (await say(as_, craig, trip, True)).status_code == 200
    refused = await say(as_, mark, trip, False)
    assert refused.status_code == 409
    assert refused.json()["detail"] == f"{craig.display_name} has already logged it for you"
    mine = await say(as_, craig, trip, False, everyone=False)
    assert mine.status_code == 409
    assert mine.json()["detail"] == "You have already said. Undo that first"


async def test_we_didnt_writes_nothing_to_a_diary_and_is_refused_against_it(
    at: Any, db: AsyncSession, as_: Call, programme: Programme, craig: Profile, mark: Profile
) -> None:
    trip = await going_trip(as_, programme, craig, mark)
    at(MORNING)
    done = await say(as_, mark, trip, False)
    assert done.status_code == 200
    assert done.json()["watched"]["you"] is False and done.json()["watched"]["by"] == []
    assert await diary(db, craig) == [] and await diary(db, mark) == []
    assert await asked(as_, craig) == []
    refused = await say(as_, craig, trip, True)
    assert refused.json()["detail"] == f"{mark.display_name} has already said you didn't watch it"
    # No film row is made for an answer that logs nothing.
    assert (await db.scalars(select(Movie).where(Movie.tmdb_id == WHN))).first() is None


async def test_we_didnt_is_not_said_of_somebody_whose_diary_says_they_did(
    at: Any,
    db: AsyncSession,
    as_: Call,
    programme: Programme,
    craig: Profile,
    mark: Profile,
    alex: Profile,
) -> None:
    trip = await going_trip(as_, programme, craig, mark, alex)
    movie = await film(db)
    await viewing(db, movie, mark, MON)
    at(MORNING)
    assert (await say(as_, craig, trip, False)).status_code == 200
    rows = {
        row.profile_id: row.watched for row in (await db.scalars(select(CinemaTripWatch))).all()
    }
    assert rows == {craig.id: False, alex.id: False}


async def test_just_me_leaves_the_others_to_be_asked_each_for_themselves(
    at: Any,
    db: AsyncSession,
    as_: Call,
    programme: Programme,
    craig: Profile,
    mark: Profile,
    alex: Profile,
) -> None:
    trip = await going_trip(as_, programme, craig, mark, alex)
    at(MORNING)
    assert (await say(as_, mark, trip, True, everyone=False)).status_code == 200
    assert len(await diary(db, mark)) == 1 and await diary(db, craig) == []
    [ask] = await asked(as_, craig)
    assert ask["watchedNames"] == [mark.display_name] and ask["justYou"] is True
    # Craig's answer is now his alone, even sent as for everyone, as a night's is.
    assert (await say(as_, craig, trip, False, everyone=False)).status_code == 200
    [for_alex] = await asked(as_, alex)
    assert for_alex["justYou"] is True and for_alex["watchedNames"] == [mark.display_name]
    rows = {
        row.profile_id: row.watched for row in (await db.scalars(select(CinemaTripWatch))).all()
    }
    assert rows == {mark.id: True, craig.id: False}


async def test_a_film_in_the_trash_is_not_logged_but_we_didnt_still_is(
    at: Any, db: AsyncSession, as_: Call, programme: Programme, craig: Profile, mark: Profile
) -> None:
    trip = await going_trip(as_, programme, craig, mark)
    await film(db, trashed=True)
    at(MORNING)
    [ask] = await asked(as_, craig)
    assert ask["movieId"] is None
    refused = await say(as_, craig, trip, True)
    assert refused.status_code == 409 and refused.json()["detail"] == "That film is in the Trash"
    assert (await say(as_, craig, trip, False)).status_code == 200


# ---------------------------------------------------------------------------
# Undo
# ---------------------------------------------------------------------------


async def test_undo_removes_exactly_what_that_answer_wrote(
    at: Any,
    db: AsyncSession,
    as_: Call,
    programme: Programme,
    craig: Profile,
    mark: Profile,
    alex: Profile,
) -> None:
    trip = await going_trip(as_, programme, craig, mark, alex)
    movie = await film(db)
    older = await viewing(db, movie, craig, date(2025, 3, 1))
    at(MORNING)
    assert (await say(as_, craig, trip, True)).status_code == 200
    # Mark has rated his since: it is his own by now, and stays.
    [marks] = await diary(db, mark)
    marks.personal_rating = Decimal("4.5")
    await db.flush()
    undone = await say(as_, craig, trip, None)
    assert undone.status_code == 200, undone.text
    assert undone.json()["watched"]["asked"] is True and undone.json()["watched"]["you"] is None
    craigs = [row for row in await diary(db, craig) if row.id != older.id]
    assert [row.deleted_at is not None for row in craigs] == [True]
    assert older.deleted_at is None
    [alexs] = await diary(db, alex)
    assert alexs.deleted_at is not None
    assert (await diary(db, mark))[0].deleted_at is None
    rows = {r.profile_id for r in (await db.scalars(select(CinemaTripWatch))).all()}
    assert rows == {mark.id}
    assert len(await asked(as_, craig)) == 1 and len(await asked(as_, alex)) == 1
    assert await asked(as_, mark) == []
    # Mark can take back what was said of him, for himself alone; then he is asked too.
    assert (await say(as_, mark, trip, None)).status_code == 200
    assert (await diary(db, mark))[0].deleted_at is not None
    assert len(await asked(as_, mark)) == 1
    # Nothing left to take back: a retry, answered with the trip.
    again = await say(as_, mark, trip, None)
    assert again.status_code == 200 and again.json()["watched"]["asked"] is True


async def test_undo_leaves_a_viewing_letterboxd_has_matched(
    at: Any, db: AsyncSession, as_: Call, programme: Programme, craig: Profile, mark: Profile
) -> None:
    trip = await going_trip(as_, programme, craig, mark)
    at(MORNING)
    assert (await say(as_, craig, trip, True, everyone=False)).status_code == 200
    [mine] = await diary(db, craig)
    mine.letterboxd_viewing_id = "123456"
    await db.flush()
    assert (await say(as_, craig, trip, None)).status_code == 200
    [still] = await diary(db, craig)
    assert still.deleted_at is None
    assert (await db.scalars(select(CinemaTripWatch))).first() is None


# ---------------------------------------------------------------------------
# The data
# ---------------------------------------------------------------------------


async def test_090_will_not_drop_an_answer_and_round_trips_when_there_is_none(
    db_conn: AsyncConnection,
) -> None:
    migration = _migration("090_cinema_trip_watches.py")
    proposer, trip = uuid.uuid4(), uuid.uuid4()
    await db_conn.execute(
        text("INSERT INTO profiles (id, display_name, role) VALUES (:id, :name, 'viewer')"),
        {"id": proposer, "name": f"an2-{proposer.hex[:8]}"},
    )
    await db_conn.execute(
        text(
            "INSERT INTO cinema_trips (id, client_request_id, proposer_id, film_key, film_title,"
            " venue_name, starts_utc) VALUES (:id, :request, :proposer, 'tmdb-891621',"
            " 'Wild Horse Nine', 'ODEON Glasgow Quay', '2026-11-09 20:10')"
        ),
        {"id": trip, "request": uuid.uuid4(), "proposer": proposer},
    )
    await db_conn.execute(
        text(
            "INSERT INTO cinema_trip_watches (id, trip_id, profile_id, watched, said_by) VALUES"
            " (:id, :trip, :who, false, :who)"
        ),
        {"id": uuid.uuid4(), "trip": trip, "who": proposer},
    )
    with pytest.raises(Exception, match="downgrade 090 requires owner review"):
        async with db_conn.begin_nested():
            await db_conn.run_sync(_run(migration.downgrade))
    await db_conn.execute(text("DELETE FROM cinema_trip_watches WHERE trip_id = :id"), {"id": trip})
    await db_conn.run_sync(_run(migration.downgrade))
    assert await db_conn.scalar(text("SELECT to_regclass('cinema_trip_watches')")) is None
    await db_conn.run_sync(_run(migration.upgrade))
    names = set(
        (
            await db_conn.execute(
                text("SELECT indexname FROM pg_indexes WHERE tablename = 'cinema_trip_watches'")
            )
        )
        .scalars()
        .all()
    )
    assert names >= {"ix_cinema_trip_watches_profile", "uq_cinema_trip_watch"}
    # One answer per person per trip.
    await db_conn.execute(
        text(
            "INSERT INTO cinema_trip_watches (id, trip_id, profile_id, watched) VALUES"
            " (gen_random_uuid(), :trip, :who, true)"
        ),
        {"trip": trip, "who": proposer},
    )
    with pytest.raises(Exception, match="uq_cinema_trip_watch"):
        async with db_conn.begin_nested():
            await db_conn.execute(
                text(
                    "INSERT INTO cinema_trip_watches (id, trip_id, profile_id, watched) VALUES"
                    " (gen_random_uuid(), :trip, :who, false)"
                ),
                {"trip": trip, "who": proposer},
            )
