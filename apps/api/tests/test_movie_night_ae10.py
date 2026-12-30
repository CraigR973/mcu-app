"""AE10 (#355): who is watching picked as a night starts and pushed at once; nights nobody chose a
film for close themselves; and the Letterboxd import claims a viewing logged in the app.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.collection_item import CollectionItem
from src.models.movie import Movie
from src.models.movie_night import (
    MovieNightParticipant,
    MovieNightSession,
    new_invite_token,
)
from src.models.profile import Profile
from src.models.watch_log import WatchLog
from src.services.letterboxd.diary import DiaryEntry
from src.services.letterboxd.importer import run_import
from src.services.movie_night.reminding import london_day
from src.services.movie_night.sessions import morning_after
from tests.test_movie_night_send import RecordingSender, _as, _invites, _person, _phone
from tests.test_movie_night_send import _clear_overrides as _clear_overrides
from tests.test_movie_night_send import db as db
from tests.test_movie_night_send import pushes as pushes


async def _film(
    db: AsyncSession,
    title: str,
    *,
    genre: str | None = None,
    runtime: int | None = 100,
    formats: tuple[str, ...] = ("blu_ray",),
    media_type: str = "film",
    owned: bool = True,
    tmdb_id: int | None = None,
    place: tuple[str, str, str] | None = None,
) -> Movie:
    movie = Movie(
        id=uuid.uuid4(),
        tmdb_id=tmdb_id,
        title=f"{title} {uuid.uuid4().hex[:6]}",
        original_title=title,
        media_type=media_type,
        year=2001,
        runtime_minutes=runtime,
        genres=[{"id": 1, "name": genre}] if genre else None,
    )
    db.add(movie)
    await db.flush()
    if owned:
        location, section, shelf = place or (None, None, None)
        db.add(
            CollectionItem(
                id=uuid.uuid4(),
                movie_id=movie.id,
                formats=list(formats),
                location=location,
                section=section,
                shelf=shelf,
            )
        )
        await db.flush()
    return movie


async def _watch(
    db: AsyncSession,
    person: Profile,
    movie: Movie,
    *,
    rating: str | None = None,
    day: date = date(2026, 10, 1),
    viewing_id: str | None = None,
) -> WatchLog:
    viewing = WatchLog(
        id=uuid.uuid4(),
        movie_id=movie.id,
        user_id=person.id,
        watched_at=day,
        personal_rating=Decimal(rating) if rating else None,
        letterboxd_viewing_id=viewing_id,
    )
    db.add(viewing)
    await db.flush()
    return viewing


async def _night(
    db: AsyncSession,
    *people: Profile,
    filters: dict[str, object] | None = None,
    created: datetime | None = None,
    planned: datetime | None = None,
) -> MovieNightSession:
    night = MovieNightSession(
        id=uuid.uuid4(),
        created_by=people[0].id,
        invite_token=new_invite_token(),
        filters=filters or {},
        planned_start_utc=planned,
    )
    if created is not None:
        night.created_at = created
    db.add(night)
    await db.flush()
    for person in people:
        db.add(MovieNightParticipant(id=uuid.uuid4(), session_id=night.id, user_id=person.id))
    await db.flush()
    return night


# ---------------------------------------------------------------------------
# B — ten films, each there for a reason
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# A — who is watching, picked as it starts; the push goes at once
# ---------------------------------------------------------------------------


async def test_starting_a_night_for_mark_puts_him_in_it_and_pushes_it_once(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    phone = await _phone(db, mark)

    async with _as(db, craig) as client:
        created = await client.post("/api/v1/movie-night", json={"userIds": [str(mark.id)]})
        assert created.status_code == 201, created.text
        body = created.json()
        # AJ2 (#411): a send names its people; sending Mark it again changes nothing.
        again = await client.post(
            f"/api/v1/movie-night/{body['id']}/send", json={"userIds": [str(mark.id)]}
        )
        assert again.status_code == 200, again.text

    people = {person["id"]: person for person in body["people"]}
    assert people[str(mark.id)]["invited"] is True
    assert str(mark.id) not in {person["id"] for person in body["invitable"]}
    assert pushes.sent == [phone], "pushed at once, and the later send did not push again"
    night = await db.get(MovieNightSession, uuid.UUID(body["id"]))
    assert night is not None
    (invite,) = await _invites(db, night, mark)
    # AL3 (#422): in the words Home uses for it.
    assert invite.title == f"{craig.display_name} asked you to a movie night"


async def test_starting_a_night_for_nobody_sends_nothing(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    await _phone(db, mark)

    async with _as(db, craig) as client:
        created = await client.post("/api/v1/movie-night", json={"filters": {"fourK": True}})
    assert created.status_code == 201, created.text
    assert [person["id"] for person in created.json()["people"]] == [str(craig.id)]
    assert created.json()["filters"] == {"fourK": True}
    assert pushes.sent == []


async def test_starting_a_night_for_someone_who_cannot_sign_in_starts_nothing(
    db: AsyncSession,
) -> None:
    craig = await _person(db, "Craig")
    unset = Profile(id=uuid.uuid4(), display_name=f"Unset {uuid.uuid4().hex[:6]}", pin_hash=None)
    db.add(unset)
    await db.flush()

    async with _as(db, craig) as client:
        refused = await client.post("/api/v1/movie-night", json={"userIds": [str(unset.id)]})
    assert refused.status_code == 422, refused.text
    started = await db.scalar(
        select(func.count(MovieNightSession.id)).where(MovieNightSession.created_by == craig.id)
    )
    assert started == 0


async def test_the_list_says_who_a_new_night_can_be_sent_to(db: AsyncSession) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    unset = Profile(id=uuid.uuid4(), display_name=f"Unset {uuid.uuid4().hex[:6]}", pin_hash=None)
    db.add(unset)
    await db.flush()

    async with _as(db, craig) as client:
        listed = await client.get("/api/v1/movie-night")
    assert listed.status_code == 200, listed.text
    names = {person["id"] for person in listed.json()["people"]}
    assert str(mark.id) in names
    assert str(craig.id) not in names and str(unset.id) not in names


# ---------------------------------------------------------------------------
# C — how far each person has got, never which films
# ---------------------------------------------------------------------------


async def test_opening_the_night_says_you_have_it_open(db: AsyncSession) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)

    async with _as(db, mark) as client:
        assert (await client.get(f"/api/v1/movie-night/{night.id}")).status_code == 200
    async with _as(db, craig) as client:
        body = (await client.get(f"/api/v1/movie-night/{night.id}")).json()
    mark_seen = next(person for person in body["people"] if person["id"] == str(mark.id))
    assert mark_seen["lastSeen"] is not None


# ---------------------------------------------------------------------------
# D — where the disc is, and "Log it for both of us"
# ---------------------------------------------------------------------------


def test_the_day_is_the_one_it_is_in_london() -> None:
    assert london_day(datetime(2026, 7, 10, 23, 30)) == date(2026, 7, 11)  # BST
    assert london_day(datetime(2026, 11, 11, 23, 30)) == date(2026, 11, 11)  # GMT


def _entry(viewing_id: str, film: Movie, watched: date, rating: str | None = None) -> DiaryEntry:
    return DiaryEntry(
        viewing_id=viewing_id,
        watched_at=watched,
        title=film.title,
        year=film.year,
        rating=Decimal(rating) if rating else None,
        is_rewatch=False,
    )


async def test_a_letterboxd_viewing_claims_the_one_logged_in_the_app(db: AsyncSession) -> None:
    craig = await _person(db, "Craig")
    film = await _film(db, "Logged twice")
    app_logged = await _watch(db, craig, film, day=date(2026, 11, 11))

    report = await run_import(
        db, craig, [_entry("70001", film, date(2026, 11, 12), "4.0")], dry_run=False
    )

    assert report.merged == 1 and report.written == 1
    rows = list(await db.scalars(select(WatchLog).where(WatchLog.movie_id == film.id)))
    assert [row.id for row in rows] == [app_logged.id], "one viewing, not two"
    assert rows[0].letterboxd_viewing_id == "70001"
    assert rows[0].watched_at == date(2026, 11, 12)
    assert rows[0].personal_rating == Decimal("4.0")


async def test_a_viewing_more_than_a_day_apart_is_another_viewing(db: AsyncSession) -> None:
    craig = await _person(db, "Craig")
    film = await _film(db, "Watched twice")
    app_logged = await _watch(db, craig, film, day=date(2026, 11, 8))

    report = await run_import(db, craig, [_entry("70002", film, date(2026, 11, 11))], dry_run=False)

    assert report.merged == 0 and report.written == 1
    rows = list(await db.scalars(select(WatchLog).where(WatchLog.movie_id == film.id)))
    assert len(rows) == 2
    assert app_logged.letterboxd_viewing_id is None


async def test_the_closest_app_viewing_is_claimed_first(db: AsyncSession) -> None:
    craig = await _person(db, "Craig")
    film = await _film(db, "Two evenings")
    day_before = await _watch(db, craig, film, day=date(2026, 11, 10))
    same_day = await _watch(db, craig, film, day=date(2026, 11, 11))

    await run_import(db, craig, [_entry("70003", film, date(2026, 11, 11))], dry_run=False)

    assert same_day.letterboxd_viewing_id == "70003"
    assert day_before.letterboxd_viewing_id is None


async def test_a_dry_run_claims_nothing(db: AsyncSession) -> None:
    craig = await _person(db, "Craig")
    film = await _film(db, "Rehearsed")
    app_logged = await _watch(db, craig, film, day=date(2026, 11, 11))

    report = await run_import(db, craig, [_entry("70004", film, date(2026, 11, 11))])

    assert report.dry_run and report.merged == 1
    assert app_logged.letterboxd_viewing_id is None


async def test_another_persons_app_viewing_is_never_claimed(db: AsyncSession) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    film = await _film(db, "Watched together")
    marks = await _watch(db, mark, film, day=date(2026, 11, 11))

    report = await run_import(db, craig, [_entry("70005", film, date(2026, 11, 11))], dry_run=False)

    assert report.merged == 0 and report.written == 1
    assert marks.letterboxd_viewing_id is None


# ---------------------------------------------------------------------------
# E — nights nobody touched close themselves
# ---------------------------------------------------------------------------


async def _reload(db: AsyncSession, night: MovieNightSession) -> MovieNightSession:
    fresh = await db.scalar(
        select(MovieNightSession)
        .where(MovieNightSession.id == night.id)
        .execution_options(populate_existing=True)
    )
    assert fresh is not None
    return fresh


async def test_a_night_for_that_evening_closes_at_six_the_next_morning(db: AsyncSession) -> None:
    """AU1 (#475): every night ends by its date; with no time planned, the day it was started."""
    craig = await _person(db, "Craig")
    started = utcnow() - timedelta(days=3)
    night = await _night(db, craig, created=started)

    async with _as(db, craig) as client:
        listed = (await client.get("/api/v1/movie-night")).json()
    shown = next(item for item in listed["items"] if item["id"] == str(night.id))
    assert shown["status"] == "ended"
    closed = await _reload(db, night)
    assert closed.ended_at_utc == morning_after(started), "closed when it became due"


async def test_a_planned_night_closes_at_six_the_morning_after_its_date(db: AsyncSession) -> None:
    craig = await _person(db, "Craig")
    long_ago = utcnow() - timedelta(days=9)
    to_come = await _night(db, craig, created=long_ago, planned=utcnow() + timedelta(days=5))
    planned_past = utcnow() - timedelta(days=3)
    past = await _night(db, craig, created=long_ago, planned=planned_past)

    async with _as(db, craig) as client:
        assert (await client.get("/api/v1/movie-night")).status_code == 200
    assert (await _reload(db, to_come)).status == "open"
    closed = await _reload(db, past)
    assert closed.status == "ended"
    assert closed.ended_at_utc == morning_after(planned_past)


async def test_a_closed_nights_invite_and_choosing_stop_working(db: AsyncSession) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark, created=utcnow() - timedelta(days=3))
    # Nothing was chosen, so it is due.
    async with _as(db, mark) as client:
        refused = await client.post(
            f"/api/v1/movie-night/{night.id}/settle", json={"filmId": str(uuid.uuid4())}
        )
    assert refused.status_code == 409, refused.text
    other = await _person(db, "Alex")
    async with _as(db, other) as client:
        joined = await client.post(f"/api/v1/movie-night/join/{night.invite_token}")
    # AL3 (#422): the link says the night is over, rather than that there is no such link.
    assert joined.status_code == 410, joined.text
    assert joined.json()["detail"] == "That movie night is over"
