"""AL3 (#422): honest asking. Who has really been told, and where a night waits for them.

**What this proves:** somebody asked to a night reads as told, held or not told, with why, from
what became of their notification, until they open it; a link to a night that is over says so,
and adds nobody; and a night somebody was asked to is on their Home until they open it, then a
night in progress until it ends, never both and never anybody else's.

**What it does not:** a push arriving on a phone (`test_movie_night_send.py` says why). Trips
are in `test_cinema_trips.py`, with their programme.
"""

from __future__ import annotations

import uuid
from datetime import datetime, time, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie_night import MovieNightParticipant, MovieNightSession
from src.models.notification import Notification, PushSubscription
from src.models.profile import Profile, UserRole
from src.services.movie_night.sessions import (
    add_suggestion,
    asked_by,
    invite_key,
    invite_title,
)
from src.services.notifications import (
    DeliveryOutcome,
    DeliveryResult,
    get_or_create_preferences,
)
from src.services.push_transport import set_push_sender
from tests.test_movie_night_ae10 import _film, _night, _reload
from tests.test_movie_night_al2 import _tmdb as _tmdb
from tests.test_movie_night_send import RecordingSender, _as, _person, _phone
from tests.test_movie_night_send import _clear_overrides as _clear_overrides
from tests.test_movie_night_send import db as db
from tests.test_movie_night_send import pushes as pushes


async def _start(db: AsyncSession, who: Profile, *asked: Profile, **more: object) -> dict:
    async with _as(db, who) as client:
        answer = await client.post(
            "/api/v1/movie-night",
            json={"filters": {}, "userIds": [str(p.id) for p in asked], **more},
        )
    assert answer.status_code == 201, answer.text
    return dict(answer.json())


async def _open(db: AsyncSession, who: Profile, night_id: str) -> dict:
    """The night's page, as ``who``: which is what opening it is."""
    async with _as(db, who) as client:
        answer = await client.get(f"/api/v1/movie-night/{night_id}")
    assert answer.status_code == 200, answer.text
    return dict(answer.json())


async def _home(db: AsyncSession, who: Profile) -> dict:
    async with _as(db, who) as client:
        answer = await client.get("/api/v1/needs-you")
    assert answer.status_code == 200, answer.text
    return dict(answer.json())


def _told(night: dict, who: Profile) -> dict | None:
    return next(p for p in night["people"] if p["id"] == str(who.id))["told"]


def _at(value: str) -> datetime:
    return datetime.fromisoformat(value).replace(tzinfo=None)


# ---------------------------------------------------------------------------
# Who has been told
# ---------------------------------------------------------------------------


async def test_somebody_whose_phone_took_it_has_been_told(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    await _phone(db, mark)
    before = utcnow()

    night = await _start(db, craig, mark)

    assert len(pushes.sent) == 1
    told = _told(night, mark)
    assert told is not None
    assert (told["state"], told["why"]) == ("told", None)
    assert before <= _at(told["at"]) <= utcnow()
    assert _told(night, craig) is None, "whoever started it was asked by nobody"


async def test_somebody_with_no_phone_set_up_has_not_been_told_and_it_says_why(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")

    night = await _start(db, craig, mark)

    assert pushes.sent == []
    assert _told(night, mark) == {"state": "notTold", "at": None, "why": "noPhone"}
    assert next(p for p in night["people"] if p["id"] == str(mark.id))["invited"] is True


async def test_somebody_in_their_quiet_hours_is_held_until_they_end(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    await _phone(db, mark)
    now = utcnow()
    ends = (now + timedelta(hours=3)).replace(second=0, microsecond=0)
    preference = await get_or_create_preferences(db, mark.id)
    preference.quiet_hours_timezone = "UTC"
    preference.quiet_hours_start = (now - timedelta(hours=1)).time().replace(microsecond=0)
    preference.quiet_hours_end = ends.time()
    await db.flush()

    night = await _start(db, craig, mark)

    assert pushes.sent == []
    told = _told(night, mark)
    assert told is not None
    assert (told["state"], told["why"]) == ("held", "quietHours")
    assert _at(told["at"]) == ends


async def test_somebody_who_takes_one_round_up_a_day_is_held_until_it(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    await _phone(db, mark)
    preference = await get_or_create_preferences(db, mark.id)
    preference.digest_mode = True
    preference.quiet_hours_timezone = "UTC"
    preference.quiet_hours_start = preference.quiet_hours_end = None
    preference.digest_hour_local = (utcnow() + timedelta(hours=2)).hour
    await db.flush()

    told = _told(await _start(db, craig, mark), mark)

    assert pushes.sent == []
    assert told is not None
    assert (told["state"], told["why"]) == ("held", "dailyRoundUp")
    assert _at(told["at"]).time() == time(hour=preference.digest_hour_local)


async def test_somebody_with_movie_nights_switched_off_has_not_been_told(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    await _phone(db, mark)
    preference = await get_or_create_preferences(db, mark.id)
    preference.movie_night_enabled = False
    await db.flush()

    told = _told(await _start(db, craig, mark), mark)

    assert pushes.sent == []
    assert told == {"state": "notTold", "at": None, "why": "switchedOff"}


class _Refusing:
    """A push service that answers, and takes nothing."""

    async def send(self, subscription: PushSubscription, payload: bytes) -> DeliveryResult:
        del subscription, payload
        return DeliveryResult(DeliveryOutcome.failed, 500)


class _FallsOver:
    async def send(self, subscription: PushSubscription, payload: bytes) -> DeliveryResult:
        raise RuntimeError("no push service")


@pytest.mark.parametrize(
    ("sender", "why"), [(_Refusing(), "cannotReach"), (_FallsOver(), "waiting")]
)
async def test_a_push_that_did_not_arrive_is_not_called_sent(
    db: AsyncSession, pushes: RecordingSender, sender: object, why: str
) -> None:
    """Refused for good, or still queued after the send fell over: neither has told anybody."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    await _phone(db, mark)
    set_push_sender(sender)  # type: ignore[arg-type]

    told = _told(await _start(db, craig, mark), mark)

    assert told == {"state": "notTold", "at": None, "why": why}


async def test_a_paused_account_is_not_the_others_business(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """Paused after they were asked, before anything was sent: the night says they could not be
    reached, not why."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _start(db, craig, mark)
    ask = await db.scalar(
        select(Notification).where(
            Notification.dedupe_key == invite_key(uuid.UUID(night["id"]), mark.id)
        )
    )
    assert ask is not None
    ask.suppressed_reason = "paused"
    await db.flush()

    assert _told(await _open(db, craig, night["id"]), mark) == {
        "state": "notTold",
        "at": None,
        "why": "cannotReach",
    }


async def test_once_they_have_opened_it_their_picks_say_more(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _start(db, craig, mark)
    assert _told(await _open(db, craig, night["id"]), mark) is not None

    await _open(db, mark, night["id"])

    assert _told(await _open(db, craig, night["id"]), mark) is None


async def test_somebody_who_came_by_the_link_was_asked_by_nobody(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _start(db, craig)

    async with _as(db, mark) as client:
        joined = await client.post(f"/api/v1/movie-night/join/{night['inviteToken']}")

    assert joined.status_code == 200, joined.text
    person = next(p for p in joined.json()["people"] if p["id"] == str(mark.id))
    assert (person["invited"], person["told"]) == (False, None)


async def test_a_night_that_is_over_no_longer_says_who_was_told(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _start(db, craig, mark)
    async with _as(db, craig) as client:
        ended = await client.post(f"/api/v1/movie-night/{night['id']}/end")

    assert _told(ended.json(), mark) is None


async def test_the_list_of_nights_says_it_too(db: AsyncSession, pushes: RecordingSender) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    await _start(db, craig, mark)

    async with _as(db, craig) as client:
        listed = (await client.get("/api/v1/movie-night")).json()["items"]

    assert [_told(night, mark) for night in listed] == [
        {"state": "notTold", "at": None, "why": "noPhone"}
    ]


# ---------------------------------------------------------------------------
# The link
# ---------------------------------------------------------------------------


async def test_a_link_to_a_night_that_is_over_says_so_and_adds_nobody(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _start(db, craig)
    async with _as(db, craig) as client:
        await client.post(f"/api/v1/movie-night/{night['id']}/end")

    async with _as(db, mark) as client:
        joined = await client.post(f"/api/v1/movie-night/join/{night['inviteToken']}")

    assert joined.status_code == 410, joined.text
    assert joined.json()["detail"] == "That movie night is over"
    on_it = await db.scalars(
        select(MovieNightParticipant.user_id).where(
            MovieNightParticipant.session_id == uuid.UUID(night["id"])
        )
    )
    assert on_it.all() == [craig.id]


async def test_the_link_to_a_night_that_is_over_still_opens_it_for_those_on_it(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _start(db, craig, mark)
    async with _as(db, craig) as client:
        await client.post(f"/api/v1/movie-night/{night['id']}/end")

    async with _as(db, mark) as client:
        joined = await client.post(f"/api/v1/movie-night/join/{night['inviteToken']}")

    assert joined.status_code == 200, joined.text
    assert (joined.json()["id"], joined.json()["status"]) == (night["id"], "ended")


async def test_a_link_that_never_was_is_still_not_valid(db: AsyncSession) -> None:
    mark = await _person(db, "Mark")
    async with _as(db, mark) as client:
        joined = await client.post("/api/v1/movie-night/join/never-a-link-to-anything")
    assert joined.status_code == 404, joined.text
    assert joined.json()["detail"] == "That invite is not valid"


async def test_a_due_night_closed_by_its_own_link_stays_closed(db: AsyncSession) -> None:
    """The link is refused, and the closing it noticed is kept."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, created=utcnow() - timedelta(days=3))

    async with _as(db, mark) as client:
        joined = await client.post(f"/api/v1/movie-night/join/{night.invite_token}")

    assert joined.status_code == 410, joined.text
    assert (await _reload(db, night)).status == "ended"


# ---------------------------------------------------------------------------
# Home
# ---------------------------------------------------------------------------


def test_the_push_and_home_name_who_asked_in_the_same_words() -> None:
    assert invite_title("Mark") == "Mark asked you to a movie night"
    assert asked_by(invite_title("Mark")) == "Mark"
    # The invitations sent before AL3.
    assert asked_by("Craig started a movie night") == "Craig"
    assert asked_by("It's a match — Heat") is None


async def test_a_night_you_were_asked_to_is_on_home_until_you_open_it(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """With who asked, who else is on it and how many films, whether or not they were told."""
    craig, mark, sam = [await _person(db, name) for name in ("Craig", "Mark", "Sam")]
    night = await _start(db, craig, mark, sam)
    row = await db.get(MovieNightSession, uuid.UUID(night["id"]))
    assert row is not None
    for n in range(4):
        film = await _film(db, f"Idea {n}")
        film.poster_path = f"/idea-{n}.jpg" if n != 2 else None
        await add_suggestion(db, session=row, user=craig, movie_id=film.id)
    await db.flush()
    async with _as(db, craig) as client:
        films = (await client.get(f"/api/v1/movie-night/{night['id']}/candidates")).json()["total"]

    home = await _home(db, mark)

    (invite,) = home["nightInvites"]
    assert invite == {
        "sessionId": night["id"],
        "fromName": craig.display_name,
        "withNames": [sam.display_name],
        "films": films,
        # The first three on the list that have one: the newest ideas are at its top.
        "posters": ["/idea-3.jpg", "/idea-1.jpg", "/idea-0.jpg"],
        "plannedStart": None,
        "createdAt": night["createdAt"],
        "settledOn": None,
    }
    assert home["nightInProgress"] is None

    await _open(db, mark, night["id"])
    home = await _home(db, mark)
    assert home["nightInvites"] == []
    assert home["nightInProgress"]["sessionId"] == night["id"]
    assert (await _home(db, sam))["nightInvites"] != [], "Sam has still not opened it"


async def test_home_names_whoever_asked_not_whoever_started_it(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = [await _person(db, name) for name in ("Craig", "Mark", "Sam")]
    night = await _start(db, craig, mark)
    async with _as(db, mark) as client:
        sent = await client.post(
            f"/api/v1/movie-night/{night['id']}/send", json={"userIds": [str(sam.id)]}
        )
    assert sent.status_code == 200, sent.text

    (invite,) = (await _home(db, sam))["nightInvites"]
    assert invite["fromName"] == mark.display_name
    assert invite["withNames"] == [craig.display_name]


async def test_an_invitation_is_only_ever_the_readers_own(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """The people who keep the shelves share Needs you (AE8). An evening is not a shelf job."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    for keeper in (craig, mark):
        keeper.keeps_shelves = True
    await db.flush()
    await _start(db, craig, mark)

    assert (await _home(db, craig))["nightInvites"] == []
    assert len((await _home(db, mark))["nightInvites"]) == 1


async def test_a_night_in_progress_says_how_far_you_have_got_until_it_ends(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _start(db, craig, mark)
    heat = await _film(db, "Heat")
    async with _as(db, craig) as client:
        added = await client.post(
            f"/api/v1/movie-night/{night['id']}/suggestions", json={"movieId": str(heat.id)}
        )
    films = added.json()["total"]

    progress = (await _home(db, craig))["nightInProgress"]
    assert progress == {
        "sessionId": night["id"],
        "withNames": [mark.display_name],
        "films": films,
        "yourPicks": 1,
        "state": "choosing",
        "matchTitle": None,
        "plannedStart": None,
        "createdAt": night["createdAt"],
        "others": 0,
    }

    async with _as(db, mark) as client:
        voted = await client.post(
            f"/api/v1/movie-night/{night['id']}/votes",
            json={"suggestionId": added.json()["addedId"], "liked": True},
        )
    assert voted.json()["match"]["title"] == heat.title
    assert (await _home(db, craig))["nightInProgress"]["matchTitle"] == heat.title

    async with _as(db, craig) as client:
        await client.post(f"/api/v1/movie-night/{night['id']}/end")
    assert (await _home(db, craig))["nightInProgress"] is None


async def test_a_planned_night_is_an_invitation_then_the_next_one_then_in_progress(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """In one place at a time."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    start = utcnow() + timedelta(days=2)
    night = await _start(db, craig, mark, plannedStart=start.isoformat() + "Z")

    def places(home: dict) -> list[str]:
        return [
            name
            for name in ("nightInvites", "nextScreening", "nightInProgress")
            if home[name] not in ([], None)
        ]

    assert places(await _home(db, craig)) == ["nextScreening"], "it is Craig's own"
    assert places(await _home(db, mark)) == ["nightInvites"]
    assert _at((await _home(db, mark))["nightInvites"][0]["plannedStart"]) == start

    await _open(db, mark, night["id"])
    assert places(await _home(db, mark)) == ["nextScreening"]

    row = await db.get(MovieNightSession, uuid.UUID(night["id"]))
    assert row is not None
    row.planned_start_utc = utcnow() - timedelta(minutes=5)
    await db.flush()
    assert places(await _home(db, mark)) == ["nightInProgress"]
    assert places(await _home(db, craig)) == ["nightInProgress"]


async def test_the_newest_night_in_progress_shows_and_the_rest_are_counted(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig = await _person(db, "Craig")
    older = await _night(db, craig, created=utcnow() - timedelta(hours=30))
    newer = await _night(db, craig, created=utcnow() - timedelta(hours=1))

    progress = (await _home(db, craig))["nightInProgress"]
    assert (progress["sessionId"], progress["others"]) == (str(newer.id), 1)
    assert progress["sessionId"] != str(older.id)


async def test_tonights_invitations_come_first_then_the_soonest_planned(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    now = utcnow()
    later = await _start(db, craig, mark, plannedStart=(now + timedelta(days=9)).isoformat() + "Z")
    sooner = await _start(db, craig, mark, plannedStart=(now + timedelta(days=1)).isoformat() + "Z")
    tonight = await _start(db, craig, mark)

    invites = (await _home(db, mark))["nightInvites"]
    assert [invite["sessionId"] for invite in invites] == [
        tonight["id"],
        sooner["id"],
        later["id"],
    ]


async def test_a_night_due_to_close_is_not_on_home_and_home_does_not_close_it(
    db: AsyncSession,
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark, created=utcnow() - timedelta(days=3))

    assert (await _home(db, mark))["nightInvites"] == []
    assert (await _home(db, craig))["nightInProgress"] is None
    assert (await _reload(db, night)).status == "open", "reading Home writes nothing"


async def test_a_member_has_their_nights_on_home_too(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, sam = await _person(db, "Craig"), await _person(db, "Sam")
    sam.role = UserRole.member
    await db.flush()
    night = await _start(db, craig, sam)

    assert [i["sessionId"] for i in (await _home(db, sam))["nightInvites"]] == [night["id"]]
