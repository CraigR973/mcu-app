"""AJ4 (#411–#413, #417): a person brings in their Letterboxd export from the app.

The export's own shape (its ZIP, its ``diary.csv``, the viewing id in each short link) is read
by ``read_diary``; the import plans in the background, settles doubtful lines by AI5's rules,
asks the rest as AI3's questions, and writes at the person's tap. Every title here is made up
(``tests/outside_world/catalogue.py``): no real diary enters git (#161).
"""

from __future__ import annotations

import asyncio
import io
import logging
import string
import uuid
import zipfile
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from typing import Any

import httpx
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.auth import create_access_token
from src.database import get_db, get_limiter_db
from src.logging_config import configure_logging
from src.main import app
from src.models.admin_action import AdminAction
from src.models.assigned_review import AssignedReview
from src.models.collection_item import CollectionItem
from src.models.movie import Movie
from src.models.profile import Profile, UserRole
from src.models.watch_log import WatchLog
from src.routers import watch_history as routes
from src.services import diary_questions as diary
from src.services.letterboxd import diary as reading
from src.services.letterboxd import upload
from src.services.letterboxd.backfill import BackfillPlan, Planned
from src.services.letterboxd.diary import DiaryParseError, read_diary
from src.tmdb.client import TMDB_BASE_URL, TMDBClient

ACCESS_SECRET = "test-access-secret-that-is-long-enough-32"
REFRESH_SECRET = "test-refresh-secret-that-is-different-32"
_BASE62 = string.digits + string.ascii_lowercase + string.ascii_uppercase
HEADER = "Date,Name,Year,Letterboxd URI,Rating,Rewatch,Tags,Watched Date\n"
JUNIPER = ("Juniper Signal", 2013)
MARIGOLD = ("Marigold Causeway", 1989)
BELLWETHER = ("Bellwether Point", 2016)


def link(viewing_id: int, kind: int = 1) -> str:
    """The short link Letterboxd gives a viewing: base 62 of ten times its id plus its kind."""
    number, code = viewing_id * 10 + kind, ""
    while number:
        number, digit = divmod(number, 62)
        code = _BASE62[digit] + code
    return f"https://boxd.it/{code}"


def diary_csv(*rows: tuple[str, int, int, str, str, str]) -> str:
    """Rows of (title, year, viewing id, watched, rating, rewatch) in the export's own shape."""
    lines = [
        f"{watched},{title},{year},{link(viewing)},{rating},{rewatch},,{watched}"
        for title, year, viewing, watched, rating, rewatch in rows
    ]
    return HEADER + "".join(line + "\n" for line in lines)


def export_zip(text: str) -> bytes:
    """An export as Letterboxd sends it: the diary, its removed entries and the rest."""
    removed = diary_csv(("Gone From The Diary", 2001, 990001, "2024-01-02", "", ""))
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("profile.csv", "Date Joined,Username\n2020-01-01,someone\n")
        archive.writestr("diary.csv", text)
        archive.writestr("deleted/diary.csv", removed)
        archive.writestr("orphaned/diary.csv", removed)
        archive.writestr("reviews.csv", "Date,Name,Year,Letterboxd URI,Rating,Review\n")
    return buffer.getvalue()


THREE = diary_csv(
    (*JUNIPER, 4001, "2025-02-01", "4.5", ""),
    (*MARIGOLD, 4002, "2025-02-03", "", "Yes"),
    (*BELLWETHER, 4003, "2025-02-05", "3", ""),
)


# ---------------------------------------------------------------------------------------------
# Reading the export
# ---------------------------------------------------------------------------------------------


def test_reads_letterboxds_own_export_and_only_its_diary() -> None:
    entries = read_diary(export_zip(THREE))

    assert [entry.viewing_id for entry in entries] == ["4001", "4002", "4003"]
    first, second, _third = entries
    assert (first.title, first.year, first.watched_at) == ("Juniper Signal", 2013, date(2025, 2, 1))
    assert str(first.rating) == "4.5" and not first.is_rewatch
    assert second.rating is None and second.is_rewatch
    # deleted/ and orphaned/ hold entries the person removed: never read.
    assert all(entry.title != "Gone From The Diary" for entry in entries)


def test_reads_its_diary_csv_alone_and_the_september_shape() -> None:
    assert [entry.viewing_id for entry in read_diary(THREE.encode())] == ["4001", "4002", "4003"]
    with_bom = "﻿" + THREE
    assert len(read_diary(with_bom.encode())) == 3

    september = (
        "WatchedDate,Slug,Name,Year,Rating,Rewatch,ViewingId\n"
        "2025-02-01,juniper-signal,Juniper Signal,2013,,No,4001\n"
    )
    assert [entry.viewing_id for entry in read_diary(september.encode())] == ["4001"]


def test_a_short_link_gives_the_viewing_id_and_nothing_else_does() -> None:
    assert reading.viewing_id_of(link(1489750098), 2) == "1489750098"
    assert reading.viewing_id_of(link(7) + "/", 2) == "7"
    with pytest.raises(DiaryParseError, match="not a diary entry's"):
        reading.viewing_id_of(link(1489750098, kind=2), 5)
    with pytest.raises(DiaryParseError, match="line 6: no Letterboxd link"):
        reading.viewing_id_of("https://letterboxd.com/someone/film/juniper-signal/", 6)
    with pytest.raises(DiaryParseError, match="no Letterboxd link"):
        reading.viewing_id_of("", 7)


@pytest.mark.parametrize(
    ("upload_bytes", "words"),
    [
        (b"PK\x03\x04 not a zip at all", "the ZIP could not be opened"),
        (b"\xff\xfe\x00 binary", "it is not text"),
        (b"Title,Year\nJuniper Signal,2013\n", "missing column(s)"),
        (
            diary_csv(
                (*JUNIPER, 4001, "2025-02-01", "", ""), (*MARIGOLD, 4001, "2025-02-02", "", "")
            ).encode(),
            "already appeared",
        ),
        (diary_csv((*JUNIPER, 4001, "1 Feb 2025", "", "")).encode(), "not an ISO date"),
    ],
)
def test_what_is_not_a_diary_is_refused_in_words(upload_bytes: bytes, words: str) -> None:
    with pytest.raises(DiaryParseError, match=words.replace("(", r"\(").replace(")", r"\)")):
        read_diary(upload_bytes)


def test_a_zip_without_a_diary_and_one_too_big_are_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("deleted/diary.csv", THREE)
    with pytest.raises(DiaryParseError, match="holds no diary.csv"):
        read_diary(buffer.getvalue())

    monkeypatch.setattr(reading, "MAX_DIARY_BYTES", 100)
    with pytest.raises(DiaryParseError, match="larger than 10 MB"):
        read_diary(export_zip(THREE))
    with pytest.raises(DiaryParseError, match="larger than 10 MB"):
        read_diary(THREE.encode())

    monkeypatch.setattr(reading, "MAX_DIARY_BYTES", 10 * 1024 * 1024)
    monkeypatch.setattr(reading, "MAX_LINES", 2)
    with pytest.raises(DiaryParseError, match="more than 2 lines"):
        read_diary(THREE.encode())


def test_no_request_url_reaches_the_log() -> None:
    """httpx logs each URL at INFO, and a TMDB search's URL holds the title searched (#161)."""
    configure_logging("INFO")
    assert logging.getLogger("httpx").getEffectiveLevel() >= logging.WARNING
    assert logging.getLogger("httpcore").getEffectiveLevel() >= logging.WARNING
    assert logging.getLogger("src").getEffectiveLevel() == logging.INFO


# ---------------------------------------------------------------------------------------------
# The import, through the API
# ---------------------------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _secrets(monkeypatch: pytest.MonkeyPatch) -> None:
    import src.auth as auth_module

    monkeypatch.setattr(auth_module.settings, "jwt_access_secret", ACCESS_SECRET)
    monkeypatch.setattr(auth_module.settings, "jwt_refresh_secret", REFRESH_SECRET)
    monkeypatch.setattr(routes.settings, "tmdb_read_token", "test-token")


@pytest.fixture(autouse=True)
def _no_imports_left() -> Iterator[None]:
    upload._jobs.clear()
    yield
    for job in upload._jobs.values():
        if job.task is not None and not job.task.done():
            job.task.cancel()
    upload._jobs.clear()


@asynccontextmanager
async def _fake_tmdb(directory: Path) -> AsyncIterator[TMDBClient]:
    from tests.outside_world.core import World
    from tests.outside_world.tmdb import handle

    world = World(directory)
    client = TMDBClient(read_token="test-token", rate=1000.0)
    client._client = httpx.AsyncClient(
        base_url=TMDB_BASE_URL,
        transport=httpx.MockTransport(lambda request: handle(request, world)),
    )
    try:
        yield client
    finally:
        await client._client.aclose()


@pytest_asyncio.fixture
async def api_session(db_conn: AsyncConnection) -> AsyncIterator[AsyncSession]:
    session = AsyncSession(
        bind=db_conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )
    try:
        yield session
    finally:
        await session.close()


@pytest_asyncio.fixture
async def client(
    api_session: AsyncSession,
    db_conn: AsyncConnection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[AsyncClient]:
    async def override_db() -> AsyncIterator[AsyncSession]:
        yield api_session

    monkeypatch.setattr(
        upload,
        "sessions",
        lambda: AsyncSession(
            bind=db_conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
        ),
    )
    monkeypatch.setattr(upload, "films", lambda: _fake_tmdb(tmp_path))
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_limiter_db] = override_db
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
            yield http
    finally:
        app.dependency_overrides.clear()


async def _person(db: AsyncSession, role: UserRole, stem: str) -> Profile:
    person = Profile(id=uuid.uuid4(), display_name=f"AJ4 {stem} {uuid.uuid4().hex[:8]}", role=role)
    db.add(person)
    await db.flush()
    return person


def _as(person: Profile) -> dict[str, str]:
    token = create_access_token(person.id, person.role, session_version=person.session_version)
    return {"Authorization": f"Bearer {token}"}


async def _send(client: AsyncClient, person: Profile, body: bytes) -> httpx.Response:
    return await client.post(
        "/api/v1/watch-history/import",
        content=body,
        headers={**_as(person), "Content-Type": "application/octet-stream"},
    )


async def _film(
    db: AsyncSession, title: str, year: int, tmdb_id: int | None, *, owned: bool
) -> Movie:
    movie = Movie(
        id=uuid.uuid4(),
        tmdb_id=tmdb_id,
        title=title,
        original_title=title,
        media_type="film",
        year=year,
        genre_ids=[18],
    )
    db.add(movie)
    await db.flush()
    if owned:
        db.add(CollectionItem(id=uuid.uuid4(), movie_id=movie.id, formats=["blu_ray"]))
        await db.flush()
    return movie


async def _plan(client: AsyncClient, person: Profile, body: bytes) -> dict[str, Any]:
    started = await _send(client, person, body)
    assert started.status_code == 202, started.text
    assert started.json()["state"] == "planning"
    await upload.finished(person.id)
    shown = await client.get("/api/v1/watch-history/import", headers=_as(person))
    assert shown.status_code == 200, shown.text
    body_json: dict[str, Any] = shown.json()
    return body_json


async def _import(client: AsyncClient, person: Profile) -> dict[str, Any]:
    confirmed = await client.post("/api/v1/watch-history/import/confirm", headers=_as(person))
    assert confirmed.status_code == 202, confirmed.text
    assert confirmed.json()["state"] == "importing"
    await upload.finished(person.id)
    shown = await client.get("/api/v1/watch-history/import", headers=_as(person))
    body_json: dict[str, Any] = shown.json()
    return body_json


async def _watches(db: AsyncSession, person: Profile) -> dict[str, uuid.UUID]:
    rows = (
        await db.execute(
            select(WatchLog.letterboxd_viewing_id, WatchLog.movie_id).where(
                WatchLog.user_id == person.id, WatchLog.deleted_at.is_(None)
            )
        )
    ).all()
    return {str(viewing): movie for viewing, movie in rows}


async def test_a_member_brings_in_their_export(
    client: AsyncClient, api_session: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    member = await _person(api_session, UserRole.member, "Robin")
    marigold = await _film(api_session, *MARIGOLD, 2102, owned=True)
    # The weekly sync already wrote this viewing: the export holds it too.
    synced = await _film(api_session, "Synced Already", 2020, None, owned=False)
    api_session.add(
        WatchLog(
            id=uuid.uuid4(),
            movie_id=synced.id,
            user_id=member.id,
            watched_at=date(2025, 3, 1),
            letterboxd_viewing_id="4004",
        )
    )
    await api_session.commit()
    four = THREE + diary_csv(("Synced Already", 2020, 4004, "2025-03-01", "", ""))[len(HEADER) :]

    plan = await _plan(client, member, export_zip(four))

    assert plan == {
        "state": "ready",
        "lines": 4,
        "filmsMatched": plan["filmsMatched"],
        "alreadyHere": 1,
        "toLog": 2,
        "toAsk": 1,
        "notFound": 0,
        "logged": 0,
        "asked": 0,
        "problem": None,
    }
    assert plan["filmsMatched"] >= 1
    assert await _watches(api_session, member) == {"4004": synced.id}  # planning writes nothing

    done = await _import(client, member)

    assert (done["state"], done["logged"], done["asked"]) == ("done", 2, 1)
    watches = await _watches(api_session, member)
    assert set(watches) == {"4001", "4002", "4004"}
    assert watches["4002"] == marigold.id
    juniper = await api_session.get(Movie, watches["4001"])
    assert juniper is not None and (juniper.tmdb_id, juniper.title) == (2101, "Juniper Signal")
    rating = await api_session.scalar(
        select(WatchLog.personal_rating).where(WatchLog.letterboxd_viewing_id == "4001")
    )
    assert str(rating) == "4.5"

    question = (
        await api_session.scalars(
            select(AssignedReview).where(AssignedReview.assigned_to == member.id)
        )
    ).one()
    assert question.kind == diary.ENTRY
    assert question.target_id == diary.entry_target(member.id, "4003")
    assert question.wording is not None
    offered = [choice for choice in question.wording["choices"] if choice["value"] != diary.NONE]
    assert sorted(choice["tmdbId"] for choice in offered) == [2103, 2104]

    audit = (
        await api_session.scalars(
            select(AdminAction).where(
                AdminAction.user_id == member.id, AdminAction.target_table == "watch_log"
            )
        )
    ).one()
    assert audit.changes == {
        "letterboxdExport": {"lines": 4, "logged": 2, "filmsAdded": 1, "asked": 1}
    }

    # Nothing of the diary is kept once it is written, and no title reached a log (#161).
    job = upload.current(member.id)
    assert job is not None and job.entries == [] and job.writes is None and job.questions == []
    for record in caplog.records:
        said = f"{record.getMessage()} {record.msg}"
        for title in ("Juniper", "Marigold", "Bellwether", "Synced Already"):
            assert title not in said, record.name


async def test_nothing_is_written_twice(client: AsyncClient, api_session: AsyncSession) -> None:
    member = await _person(api_session, UserRole.member, "Jules")
    await api_session.commit()
    await _plan(client, member, THREE.encode())
    await _import(client, member)
    before = await _watches(api_session, member)

    again = await _plan(client, member, export_zip(THREE))

    # Two watched, and the third already asked: the person's to answer, not asked again.
    assert (again["alreadyHere"], again["toLog"], again["toAsk"]) == (3, 0, 0)
    done = await _import(client, member)
    assert (done["logged"], done["asked"]) == (0, 0)
    assert await _watches(api_session, member) == before
    asked = await api_session.scalars(
        select(AssignedReview).where(AssignedReview.assigned_to == member.id)
    )
    assert len(asked.all()) == 1


async def test_the_rules_settle_what_they_can(
    db_conn: AsyncConnection, api_session: AsyncSession, tmp_path: Path
) -> None:
    """AI5's rules before AI3's questions: TMDB's only film of the title and year is written; a
    title TMDB holds twice in one year is asked; one TMDB lacks is neither."""
    member = await _person(api_session, UserRole.member, "Sky")
    await api_session.commit()

    def doubtful(viewing: str, title: str, year: int) -> Planned:
        return Planned(
            viewing_id=viewing,
            watched_at="2025-04-01",
            title=title,
            year=year,
            rating=None,
            is_rewatch=False,
            line=2,
            action="doubtful",
            reason="TMDB has no one strong match",
        )

    plan = BackfillPlan(
        person=member.display_name,
        user_id=str(member.id),
        entries=[
            doubtful("5001", *JUNIPER),
            doubtful("5002", *BELLWETHER),
            doubtful("5003", "Nothing Of The Kind", 1999),
        ],
    )
    job = upload.Job(user_id=member.id, name=member.display_name, lines=3)
    async with _fake_tmdb(tmp_path) as tmdb:
        await upload._settle(api_session, tmdb, job, plan)

    assert job.writes is not None
    [settled] = job.writes.entries
    assert (settled.viewing_id, settled.action, settled.tmdb_id) == ("5001", "new", 2101)
    assert settled.reason.startswith("found afresh: ")
    [asked] = job.questions
    assert asked.target_id == diary.entry_target(member.id, "5002")
    assert (job.to_log, job.to_ask, job.not_found) == (1, 1, 1)


async def test_a_rule_does_not_add_a_film_the_catalogue_holds_without_an_id(
    api_session: AsyncSession, tmp_path: Path
) -> None:
    member = await _person(api_session, UserRole.member, "Ash")
    await _film(api_session, *JUNIPER, None, owned=True)
    await api_session.commit()
    plan = BackfillPlan(
        person=member.display_name,
        user_id=str(member.id),
        entries=[
            Planned(
                viewing_id="6001",
                watched_at="2025-04-01",
                title=JUNIPER[0],
                year=JUNIPER[1],
                rating=None,
                is_rewatch=False,
                line=2,
                action="doubtful",
            )
        ],
    )
    job = upload.Job(user_id=member.id, name=member.display_name, lines=1)
    async with _fake_tmdb(tmp_path) as tmdb:
        await upload._settle(api_session, tmdb, job, plan)

    assert job.writes is not None and job.writes.entries == []
    [asked] = job.questions
    first = asked.wording["choices"][0]
    assert first["movieId"] is not None  # the catalogue's own row is offered first


async def test_each_person_sees_and_imports_only_their_own(
    client: AsyncClient, api_session: AsyncSession
) -> None:
    craig = await _person(api_session, UserRole.admin, "Craig")
    mark = await _person(api_session, UserRole.viewer, "Mark")
    await api_session.commit()
    await _plan(client, mark, THREE.encode())

    seen = await client.get("/api/v1/watch-history/import", headers=_as(craig))
    assert seen.json()["state"] == "none"
    refused = await client.post("/api/v1/watch-history/import/confirm", headers=_as(craig))
    assert refused.status_code == 409
    assert refused.json()["detail"] == routes.NO_PLAN
    nothing = await client.delete("/api/v1/watch-history/import", headers=_as(craig))
    assert (nothing.status_code, nothing.json()["state"]) == (200, "none")
    mine = upload.current(mark.id)
    assert mine is not None and mine.state == "ready"


async def test_refusals_are_in_words(
    client: AsyncClient, api_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    member = await _person(api_session, UserRole.member, "Kit")
    await api_session.commit()

    unsigned = await client.post("/api/v1/watch-history/import", content=THREE.encode())
    assert unsigned.status_code == 401

    wrong = await _send(client, member, b"Title,Year\nSomething,2001\n")
    assert wrong.status_code == 422
    assert wrong.json()["detail"].startswith(f"{routes.NOT_A_DIARY}: not a Letterboxd diary")

    empty = await _send(client, member, HEADER.encode())
    assert (empty.status_code, empty.json()["detail"]) == (422, routes.NO_ENTRIES)

    monkeypatch.setattr(routes, "DIARY_UPLOAD_BYTES", 50)
    big = await _send(client, member, THREE.encode())
    assert (big.status_code, big.json()["detail"]) == (413, routes.TOO_BIG)
    monkeypatch.setattr(routes, "DIARY_UPLOAD_BYTES", 30 * 1024 * 1024)

    nothing = await client.post("/api/v1/watch-history/import/confirm", headers=_as(member))
    assert (nothing.status_code, nothing.json()["detail"]) == (409, routes.NO_PLAN)

    monkeypatch.setattr(routes.settings, "tmdb_read_token", "")
    unmatched = await _send(client, member, THREE.encode())
    assert (unmatched.status_code, unmatched.json()["detail"]) == (503, routes.NO_MATCHING)
    assert upload.current(member.id) is None


async def test_one_import_at_a_time_and_a_plan_can_be_dropped(
    client: AsyncClient, api_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    member = await _person(api_session, UserRole.member, "Lee")
    await api_session.commit()
    gate = asyncio.Event()

    async def held(job: upload.Job) -> None:
        await gate.wait()

    monkeypatch.setattr(upload, "_plan", held)
    first = await _send(client, member, THREE.encode())
    assert first.status_code == 202
    second = await _send(client, member, THREE.encode())
    assert (second.status_code, second.json()["detail"]) == (409, routes.STILL_READING)

    dropped = await client.delete("/api/v1/watch-history/import", headers=_as(member))
    assert (dropped.status_code, dropped.json()["state"]) == (200, "none")
    assert upload.current(member.id) is None

    job = upload.Job(user_id=member.id, name=member.display_name, lines=3, state=upload.IMPORTING)
    upload._jobs[member.id] = job
    busy = await client.delete("/api/v1/watch-history/import", headers=_as(member))
    assert (busy.status_code, busy.json()["detail"]) == (409, routes.CANNOT_STOP)


async def test_uploads_are_limited_per_person(
    client: AsyncClient, api_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    member = await _person(api_session, UserRole.member, "Mo")
    await api_session.commit()

    async def done_at_once(job: upload.Job) -> None:
        job.state = upload.READY

    monkeypatch.setattr(upload, "_plan", done_at_once)
    answers = []
    for _ in range(7):
        answers.append((await _send(client, member, THREE.encode())).status_code)
        await upload.finished(member.id)
    assert answers == [202] * 6 + [429]


async def test_a_failure_is_said_and_logged_by_its_type_alone(
    client: AsyncClient,
    api_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    member = await _person(api_session, UserRole.member, "Pat")
    await api_session.commit()

    async def breaks(*_args: object, **_kwargs: object) -> BackfillPlan:
        raise ValueError("Juniper Signal could not be read")

    monkeypatch.setattr(upload, "plan_backfill", breaks)
    shown = await _plan(client, member, THREE.encode())

    assert (shown["state"], shown["problem"]) == ("failed", upload.PLAN_FAILED)
    failures = [record for record in caplog.records if "diary_import_failed" in str(record.msg)]
    assert failures and "ValueError" in str(failures[0].msg)
    assert all("Juniper" not in f"{record.getMessage()} {record.msg}" for record in caplog.records)
    job = upload.current(member.id)
    assert job is not None and job.entries == []
