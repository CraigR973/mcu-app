"""Batch T4, snag 11 — send a movie night to the other person, and push it now.

**What this proves:** one tap puts the other person in the night and queues one push per
person per night that opens *this* night; their settings and quiet hours still apply; and
the push goes out at once, where until 23 Sep it waited for a job that never ran — which
also held back "It's a match".

**What it does not:** a push arriving on a phone. That needs two real devices and is the
owner's check, as Batch 11's 6.2 has been since 10 Sep.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from datetime import datetime, timedelta

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from src.auth import get_current_user
from src.clock import utcnow
from src.database import get_db
from src.main import app
from src.models.movie import Movie
from src.models.movie_night import (
    MovieNightParticipant,
    MovieNightSession,
    MovieNightSuggestion,
    new_invite_token,
)
from src.models.notification import Notification, PushSubscription
from src.models.profile import Profile, UserRole
from src.services.movie_night.inviting import invite_body
from src.services.movie_night.sessions import invite_key
from src.services.notifications import (
    DeliveryOutcome,
    DeliveryResult,
    get_or_create_preferences,
)
from src.services.push_transport import set_push_sender
from tests.conftest import quiet_hours_not_now


class RecordingSender:
    """A push service that records instead of sending."""

    def __init__(self) -> None:
        self.sent: list[str] = []

    async def send(self, subscription: PushSubscription, payload: bytes) -> DeliveryResult:
        del payload
        self.sent.append(subscription.endpoint)
        return DeliveryResult(DeliveryOutcome.delivered, 201)


@pytest_asyncio.fixture
async def db(db_conn: AsyncConnection) -> AsyncIterator[AsyncSession]:
    session = AsyncSession(
        bind=db_conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )
    try:
        yield session
    finally:
        await session.close()


@pytest_asyncio.fixture
async def pushes() -> AsyncIterator[RecordingSender]:
    recorder = RecordingSender()
    set_push_sender(recorder)
    try:
        yield recorder
    finally:
        set_push_sender(None)


async def _person(db: AsyncSession, name: str) -> Profile:
    # A PIN hash, because only someone who can sign in can be sent a night. Not a real
    # hash: nothing here signs in.
    profile = Profile(
        id=uuid.uuid4(),
        display_name=f"{name} {uuid.uuid4().hex[:6]}",
        role=UserRole.viewer,
        pin_hash="test-pin-hash",
    )
    db.add(profile)
    await db.flush()
    await quiet_hours_not_now(db, profile.id)
    return profile


async def _phone(db: AsyncSession, person: Profile) -> str:
    endpoint = f"https://push.example.com/{uuid.uuid4().hex}"
    db.add(
        PushSubscription(
            id=uuid.uuid4(), user_id=person.id, endpoint=endpoint, p256dh="p" * 87, auth="a" * 22
        )
    )
    await db.flush()
    return endpoint


async def _night(db: AsyncSession, *people: Profile) -> MovieNightSession:
    night = MovieNightSession(
        id=uuid.uuid4(), created_by=people[0].id, invite_token=new_invite_token(), filters={}
    )
    db.add(night)
    await db.flush()
    for person in people:
        db.add(MovieNightParticipant(id=uuid.uuid4(), session_id=night.id, user_id=person.id))
    await db.flush()
    return night


def _as(db: AsyncSession, person: Profile) -> AsyncClient:
    async def override_db() -> AsyncIterator[AsyncSession]:
        yield db

    async def override_user() -> Profile:
        return person

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = override_user
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


@pytest_asyncio.fixture(autouse=True)
async def _clear_overrides() -> AsyncIterator[None]:
    yield
    app.dependency_overrides.clear()


async def _invites(
    db: AsyncSession, night: MovieNightSession, person: Profile
) -> list[Notification]:
    return list(
        (
            await db.execute(
                select(Notification).where(
                    Notification.dedupe_key == invite_key(night.id, person.id)
                )
            )
        ).scalars()
    )


async def test_one_tap_puts_them_in_the_night_and_pushes_it_now(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    marks_phone = await _phone(db, mark)
    night = await _night(db, craig)

    async with _as(db, craig) as client:
        response = await client.post(
            f"/api/v1/movie-night/{night.id}/send", json={"userIds": [str(mark.id)]}
        )

    assert response.status_code == 200, response.text
    body = response.json()
    invited = {person["id"]: person["invited"] for person in body["people"]}
    assert invited[str(craig.id)] is False
    assert invited[str(mark.id)] is True
    assert str(mark.id) not in {person["id"] for person in body["invitable"]}
    assert pushes.sent == [marks_phone]

    (invite,) = await _invites(db, night, mark)
    assert invite.url == f"/movie-night/{night.id}"
    assert invite.status == "sent"

    async with _as(db, mark) as client:
        listed = (await client.get("/api/v1/movie-night")).json()
    assert str(night.id) in {session["id"] for session in listed["items"]}


async def test_the_invite_names_the_shortlist_not_a_deck_to_swipe(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """Batch V3: a night is its shortlist now (#228), so the push says so — and counts right."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    await _phone(db, mark)
    night = await _night(db, craig)
    for tmdb_id, title in ((11050, "The Card Player"), (8321, "In Bruges")):
        db.add(
            MovieNightSuggestion(
                id=uuid.uuid4(),
                session_id=night.id,
                suggested_by=craig.id,
                tmdb_id=tmdb_id,
                title=title,
            )
        )
    await db.flush()

    async with _as(db, craig) as client:
        response = await client.post(
            f"/api/v1/movie-night/{night.id}/send", json={"userIds": [str(mark.id)]}
        )

    assert response.status_code == 200, response.text
    (invite,) = await _invites(db, night, mark)
    assert invite.body == "2 films to pick from. Tap to open it."
    assert "swipe" not in invite.body


async def test_the_invite_says_one_film_not_one_films() -> None:
    assert invite_body(1) == "1 film to pick from. Tap to open it."
    assert invite_body(0) == "Tap to open it."


async def test_sending_twice_does_not_buzz_a_phone_twice(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    await _phone(db, mark)
    night = await _night(db, craig)

    async with _as(db, craig) as client:
        await client.post(f"/api/v1/movie-night/{night.id}/send", json={"userIds": [str(mark.id)]})
        again = await client.post(
            f"/api/v1/movie-night/{night.id}/send", json={"userIds": [str(mark.id)]}
        )

    assert again.status_code == 200
    assert len(pushes.sent) == 1
    assert len(await _invites(db, night, mark)) == 1


async def test_quiet_hours_hold_the_push_for_the_morning(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    await _phone(db, mark)
    now = utcnow()
    preference = await get_or_create_preferences(db, mark.id)
    preference.quiet_hours_timezone = "UTC"
    preference.quiet_hours_start = (now - timedelta(hours=1)).time().replace(microsecond=0)
    preference.quiet_hours_end = (now + timedelta(hours=1)).time().replace(microsecond=0)
    await db.flush()
    night = await _night(db, craig)

    async with _as(db, craig) as client:
        response = await client.post(
            f"/api/v1/movie-night/{night.id}/send", json={"userIds": [str(mark.id)]}
        )

    assert response.status_code == 200
    assert pushes.sent == []
    (invite,) = await _invites(db, night, mark)
    assert invite.status == "queued"
    assert invite.deliver_after_utc is not None and invite.deliver_after_utc > now


async def test_a_night_that_has_ended_cannot_be_sent(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig)
    night.status = "ended"
    await db.flush()

    async with _as(db, craig) as client:
        response = await client.post(
            f"/api/v1/movie-night/{night.id}/send", json={"userIds": [str(mark.id)]}
        )

    assert response.status_code == 409
    assert pushes.sent == []
    assert await _invites(db, night, mark) == []


async def test_only_people_in_the_night_can_send_it(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig)

    async with _as(db, mark) as client:
        response = await client.post(
            f"/api/v1/movie-night/{night.id}/send", json={"userIds": [str(craig.id)]}
        )

    assert response.status_code == 404
    assert pushes.sent == []


async def test_a_match_is_pushed_to_both_at_once(db: AsyncSession, pushes: RecordingSender) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    craigs_phone, marks_phone = await _phone(db, craig), await _phone(db, mark)
    night = await _night(db, craig, mark)
    film = Movie(
        id=uuid.uuid4(),
        tmdb_id=None,
        title="Sofa Test",
        original_title="Sofa Test",
        media_type="film",
    )
    db.add(film)
    await db.flush()
    suggestion = MovieNightSuggestion(
        id=uuid.uuid4(),
        session_id=night.id,
        suggested_by=craig.id,
        movie_id=film.id,
        title="Sofa Test",
    )
    db.add(suggestion)
    await db.flush()

    async with _as(db, craig) as client:
        first = await client.post(
            f"/api/v1/movie-night/{night.id}/votes",
            json={"suggestionId": str(suggestion.id), "liked": True},
        )
    assert first.json()["match"] is None
    assert pushes.sent == []

    async with _as(db, mark) as client:
        second = await client.post(
            f"/api/v1/movie-night/{night.id}/votes",
            json={"suggestionId": str(suggestion.id), "liked": True},
        )

    assert second.json()["match"]["title"] == "Sofa Test"
    assert sorted(pushes.sent) == sorted([craigs_phone, marks_phone])


async def _suggest_exorcist(
    db: AsyncSession, night: MovieNightSession, by: Profile
) -> tuple[Movie, MovieNightSuggestion]:
    """A film identified since it was suggested: the suggestion keeps the old spreadsheet
    title with no year or poster, the film has the real ones (the review's walk, 11 Oct)."""
    film = Movie(
        id=uuid.uuid4(),
        tmdb_id=None,
        title="The Exorcist",
        original_title="The Exorcist",
        media_type="film",
        year=1973,
        poster_path="/exorcist.jpg",
    )
    db.add(film)
    await db.flush()
    suggestion = MovieNightSuggestion(
        id=uuid.uuid4(),
        session_id=night.id,
        suggested_by=by.id,
        movie_id=film.id,
        title="Exorcist, the",
    )
    db.add(suggestion)
    await db.flush()
    return film, suggestion


async def test_the_shortlist_reads_title_year_and_poster_from_the_film(
    db: AsyncSession,
) -> None:
    """Batch X12a (UX48-05): it read the snapshot, "Exorcist, the", with no year or poster."""
    from src.routers.movies import get_tmdb_client

    class NoTmdb:
        pass

    async def override_tmdb() -> AsyncIterator[NoTmdb]:
        yield NoTmdb()

    craig = await _person(db, "Craig")
    night = await _night(db, craig)
    await _suggest_exorcist(db, night, craig)

    async with _as(db, craig) as client:
        app.dependency_overrides[get_tmdb_client] = override_tmdb
        response = await client.get(f"/api/v1/movie-night/{night.id}/candidates")

    card = next(item for item in response.json()["items"] if item["movieId"])
    assert (card["title"], card["year"], card["posterPath"]) == (
        "The Exorcist",
        1973,
        "/exorcist.jpg",
    )


async def test_a_match_is_stored_on_the_session_and_shown_on_the_night(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    film, suggestion = await _suggest_exorcist(db, night, craig)

    async with _as(db, craig) as client:
        before = (await client.get(f"/api/v1/movie-night/{night.id}")).json()
        await client.post(
            f"/api/v1/movie-night/{night.id}/votes",
            json={"suggestionId": str(suggestion.id), "liked": True},
        )
    assert before["match"] is None

    async with _as(db, mark) as client:
        voted = (
            await client.post(
                f"/api/v1/movie-night/{night.id}/votes",
                json={"suggestionId": str(suggestion.id), "liked": True},
            )
        ).json()
    # The push and the answer name the film, not the snapshot.
    assert voted["match"]["title"] == "The Exorcist" and voted["match"]["year"] == 1973
    sent = (
        (await db.execute(select(Notification).where(Notification.user_id == craig.id)))
        .scalars()
        .all()
    )
    titles = [n.title for n in sent]
    assert "It's a match — The Exorcist" in titles
    # AJ2 (#411): "everyone", whatever the number, never "you both".
    match = next(n for n in sent if n.title == "It's a match — The Exorcist")
    # AL4 (#422): whoever is in, and it settles nothing until somebody says so.
    assert match.body == "Everyone who's in picked it. Tap to settle on it."

    # Opened later from the push: the night remembers it.
    async with _as(db, craig) as client:
        after = (await client.get(f"/api/v1/movie-night/{night.id}")).json()
    assert after["match"] == {
        "suggestionId": str(suggestion.id),
        "movieId": str(film.id),
        "title": "The Exorcist",
        "year": 1973,
        "posterPath": "/exorcist.jpg",
        # AE10 (#355): where the disc is and how long it runs; this film has no copy and no
        # runtime, and nothing has been logged.
        "runtimeMinutes": None,
        "places": [],
        "loggedAt": None,
    }
    stored = await db.get(MovieNightSession, night.id)
    assert stored is not None and stored.matched_suggestion_id == suggestion.id


async def test_the_invite_key_names_the_night_and_the_person() -> None:
    night, person = uuid.uuid4(), uuid.uuid4()
    assert invite_key(night, person) == f"movie-night-invite:{night}:{person}"


async def test_someone_who_cannot_sign_in_is_not_sent_a_night(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig = await _person(db, "Craig")
    unset = Profile(
        id=uuid.uuid4(), display_name=f"No PIN {uuid.uuid4().hex[:6]}", role=UserRole.viewer
    )
    db.add(unset)
    await db.flush()
    night = await _night(db, craig)

    async with _as(db, craig) as client:
        # AJ2 (#411): a night goes only to those named; naming them is refused, not skipped.
        refused = await client.post(
            f"/api/v1/movie-night/{night.id}/send", json={"userIds": [str(unset.id)]}
        )
        response = await client.get(f"/api/v1/movie-night/{night.id}")

    assert refused.status_code == 422
    body = response.json()
    assert str(unset.id) not in {person["id"] for person in body["people"]}
    assert str(unset.id) not in {person["id"] for person in body["invitable"]}


async def test_planned_start_is_stored_as_utc_and_invite_uses_recipient_timezone(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    await _phone(db, mark)
    preference = await get_or_create_preferences(db, mark.id)
    preference.quiet_hours_timezone = "America/New_York"
    await db.flush()
    # Next July, so the night is still to come: since AE10 a planned night nobody touched
    # closes two days after its planned start, and a July 2026 night is long past (#355).
    year = utcnow().year + 1
    async with _as(db, craig) as client:
        created = await client.post(
            "/api/v1/movie-night",
            json={"plannedStart": f"{year}-07-10T20:30:00+01:00"},
        )
        assert created.status_code == 201, created.text
        assert created.json()["plannedStart"] == f"{year}-07-10T19:30:00Z"
        night_id = uuid.UUID(created.json()["id"])
        night = await db.get(MovieNightSession, night_id)
        assert night is not None
        assert night.planned_start_utc == datetime(year, 7, 10, 19, 30)
        sent = await client.post(
            f"/api/v1/movie-night/{night_id}/send", json={"userIds": [str(mark.id)]}
        )
        assert sent.status_code == 200, sent.text
        listed = await client.get("/api/v1/movie-night")
        assert any(n["plannedStart"] == f"{year}-07-10T19:30:00Z" for n in listed.json()["items"])
    (invite,) = await _invites(db, night, mark)
    assert invite.body.startswith(f"Planned for 10 Jul {year} at 15:30 EDT. ")


async def test_unplanned_nights_remain_valid(db: AsyncSession) -> None:
    craig = await _person(db, "Craig")
    async with _as(db, craig) as client:
        response = await client.post("/api/v1/movie-night", json={})
    assert response.status_code == 201, response.text
    assert response.json()["plannedStart"] is None


async def test_night_details_show_each_person_history_rating_and_the_live_copy_place(
    db: AsyncSession,
) -> None:
    from datetime import date
    from decimal import Decimal

    from src.models.collection_item import CollectionItem
    from src.models.watch_log import WatchLog
    from src.routers.movies import get_tmdb_client

    class NoTmdb:
        calls = 0

        async def get_watch_providers(self, tmdb_id: int):
            self.calls += 1
            raise AssertionError("The shelf copy takes precedence over streaming")

    tmdb = NoTmdb()

    async def override_tmdb():
        yield tmdb

    craig, mark, outsider = (
        await _person(db, "Craig"),
        await _person(db, "Mark"),
        await _person(db, "Other"),
    )
    night = await _night(db, craig, mark)
    film, suggestion = await _suggest_exorcist(db, night, craig)
    film.tmdb_id = 9552
    film.imdb_id = "tt0070047"
    film.imdb_ratings_id = "tt0070047"
    film.imdb_rating = Decimal("8.1")
    film.imdb_vote_count = 12345
    film.imdb_ratings_checked_utc = datetime(2026, 10, 25, 2)
    film.runtime_minutes = 122
    db.add(
        CollectionItem(
            id=uuid.uuid4(), movie_id=film.id, formats=["blu_ray"], location="Front 2nd shelf"
        )
    )
    db.add(
        CollectionItem(
            id=uuid.uuid4(),
            movie_id=film.id,
            formats=["dvd"],
            location="Sold place",
            listing_status="sold",
        )
    )
    for person, when, rating, deleted, tmdb_id in [
        (craig, date(2026, 10, 20), None, None, 9552),
        (craig, date(2026, 9, 1), Decimal("4.5"), None, 9552),
        (craig, date(2026, 10, 21), Decimal("1"), utcnow(), 9552),
        (mark, date(2026, 10, 22), Decimal("2"), None, 9999),
        (outsider, date(2026, 10, 23), Decimal("5"), None, 9552),
    ]:
        db.add(
            WatchLog(
                id=uuid.uuid4(),
                movie_id=film.id,
                user_id=person.id,
                watched_at=when,
                personal_rating=rating,
                deleted_at=deleted,
                tmdb_id=tmdb_id,
            )
        )
    await db.flush()
    async with _as(db, craig) as client:
        app.dependency_overrides[get_tmdb_client] = override_tmdb
        response = await client.get(f"/api/v1/movie-night/{night.id}/candidates")
    assert response.status_code == 200, response.text
    card = next(c for c in response.json()["items"] if c["suggestionId"] == str(suggestion.id))
    assert card["people"] == [
        {
            "personId": str(craig.id),
            "personName": craig.display_name,
            "lastWatchedAt": "2026-10-20",
            "personalRating": 4.5,
        },
        {
            "personId": str(mark.id),
            "personName": mark.display_name,
            "lastWatchedAt": None,
            "personalRating": None,
        },
    ]
    assert card["locations"] == [{"location": "Front 2nd shelf", "section": None, "shelf": None}]
    assert (
        card["runtimeMinutes"],
        card["imdbRating"],
        card["imdbVotes"],
        card["imdbCheckedAt"],
    ) == (122, 8.1, 12345, "2026-10-25T02:00:00Z")
    assert card["streamingOn"] == []
    assert tmdb.calls == 0
    film.imdb_id = "tt9999999"
    await db.flush()
    async with _as(db, craig) as client:
        app.dependency_overrides[get_tmdb_client] = override_tmdb
        changed = await client.get(f"/api/v1/movie-night/{night.id}/candidates")
    changed_card = next(
        c for c in changed.json()["items"] if c["suggestionId"] == str(suggestion.id)
    )
    assert changed_card["imdbId"] == "tt9999999"
    assert changed_card["imdbRating"] is None and changed_card["imdbCheckedAt"] is None
    film.deleted_at = utcnow()
    await db.flush()
    async with _as(db, craig) as client:
        app.dependency_overrides[get_tmdb_client] = override_tmdb
        historical = await client.get(f"/api/v1/movie-night/{night.id}/candidates")
    historical_card = next(
        c for c in historical.json()["items"] if c["suggestionId"] == str(suggestion.id)
    )
    assert (
        next(p for p in historical_card["people"] if p["personId"] == str(craig.id))[
            "lastWatchedAt"
        ]
        == "2026-10-20"
    )


async def test_unowned_night_metadata_is_cached_without_catalogue_or_copy_rows(
    db: AsyncSession,
) -> None:
    from sqlalchemy import func

    from src.models.collection_item import CollectionItem
    from src.routers.movies import get_tmdb_client
    from src.tmdb.models import Movie as TmdbMovie
    from src.tmdb.models import WatchProviders

    class Tmdb:
        calls = 0

        async def get_movie_full(self, tmdb_id: int):
            assert not db.in_transaction()
            self.calls += 1
            return TmdbMovie(
                id=tmdb_id,
                title="Unowned",
                original_title="Unowned",
                overview="",
                runtime=99,
                imdb_id="tt0123456",
            )

        async def get_watch_providers(self, tmdb_id: int):
            assert not db.in_transaction()
            return WatchProviders.model_validate(
                {
                    "id": tmdb_id,
                    "results": {
                        "GB": {
                            "link": "https://www.themoviedb.org/watch",
                            "flatrate": [
                                {
                                    "provider_id": 8,
                                    "provider_name": "A stream",
                                    "logo_path": "/stream.jpg",
                                }
                            ],
                        }
                    },
                }
            )

    tmdb = Tmdb()

    async def override_tmdb():
        yield tmdb

    craig = await _person(db, "Craig")
    night = await _night(db, craig)
    suggestion = MovieNightSuggestion(
        id=uuid.uuid4(), session_id=night.id, tmdb_id=98765, title="Unowned", suggested_by=craig.id
    )
    db.add(suggestion)
    await db.flush()
    before = (
        await db.scalar(select(func.count()).select_from(Movie)),
        await db.scalar(select(func.count()).select_from(CollectionItem)),
    )
    async with _as(db, craig) as client:
        app.dependency_overrides[get_tmdb_client] = override_tmdb
        first = await client.get(f"/api/v1/movie-night/{night.id}/candidates")
        again = await client.get(f"/api/v1/movie-night/{night.id}/candidates")
    assert first.status_code == 200, first.text
    assert again.status_code == 200, again.text
    card = first.json()["items"][0]
    assert (card["runtimeMinutes"], card["imdbId"], card["movieId"]) == (99, "tt0123456", None)
    assert card["streamingOn"] == ["A stream"]
    assert card["streamingLink"] == "https://www.themoviedb.org/watch"
    assert tmdb.calls == 1
    after = (
        await db.scalar(select(func.count()).select_from(Movie)),
        await db.scalar(select(func.count()).select_from(CollectionItem)),
    )
    assert after == before


async def test_a_night_is_sent_only_to_the_people_ticked(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """AJ2 (#411): with three people, sending to one reaches only that one."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    sam = await _person(db, "Sam")
    await _phone(db, mark)
    await _phone(db, sam)
    night = await _night(db, craig)

    async with _as(db, craig) as client:
        response = await client.post(
            f"/api/v1/movie-night/{night.id}/send", json={"userIds": [str(sam.id)]}
        )

    assert response.status_code == 200, response.text
    in_the_night = {person["id"] for person in response.json()["people"]}
    assert str(sam.id) in in_the_night and str(mark.id) not in in_the_night
    assert str(mark.id) in {person["id"] for person in response.json()["invitable"]}
    invites = (
        await db.scalars(
            select(Notification.user_id).where(
                Notification.category == "movie_night",
                Notification.user_id.in_([mark.id, sam.id]),
            )
        )
    ).all()
    assert set(invites) == {sam.id}


async def test_a_night_with_nobody_named_is_refused(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """AJ2 (#411): it used to go to everyone; now somebody must be ticked."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig)

    async with _as(db, craig) as client:
        omitted = await client.post(f"/api/v1/movie-night/{night.id}/send", json={})
        empty = await client.post(f"/api/v1/movie-night/{night.id}/send", json={"userIds": []})

    assert (omitted.status_code, empty.status_code) == (422, 422)
    assert await db.scalar(select(Notification.id).where(Notification.user_id == mark.id)) is None
