"""Who is coming, choosing the night's film from the list, and what people are told (AL4, #422;
AT2, #474): choosing tells everyone coming once, and can be undone.
"""

from __future__ import annotations

import uuid
from datetime import datetime, time, timedelta

import pytest
from httpx import Response
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie import Movie
from src.models.movie_night import MovieNightParticipant, MovieNightSession
from src.models.notification import Notification
from src.models.profile import Profile
from src.services.movie_list import OnList, add_film
from src.services.movie_night.deciding import choose_another, settle
from src.services.movie_night.sessions import day_words, worth_having_by
from src.services.notifications import get_or_create_preferences
from tests.test_movie_night_ae10 import _film, _night
from tests.test_movie_night_al3 import _home, _start, _told
from tests.test_movie_night_send import RecordingSender, _as, _person, _phone
from tests.test_movie_night_send import _clear_overrides as _clear_overrides
from tests.test_movie_night_send import db as db
from tests.test_movie_night_send import pushes as pushes


async def _post(
    db: AsyncSession, who: Profile, night: MovieNightSession, what: str, body: dict
) -> Response:
    async with _as(db, who) as client:
        return await client.post(f"/api/v1/movie-night/{night.id}/{what}", json=body)


async def _say(
    db: AsyncSession, who: Profile, night: MovieNightSession, what: str, body: dict
) -> dict:
    answer = await _post(db, who, night, what, body)
    assert answer.status_code == 200, answer.text
    return dict(answer.json())


async def _cards(db: AsyncSession, night: MovieNightSession, who: Profile, *titles: str) -> list:
    """Films on the list, added by ``who``; their ids."""
    cards = []
    for title in titles:
        film = await _film(db, title)
        # As it is worded here: the helper makes each title its own.
        film.title = title
        await db.flush()
        added, _ = await add_film(db, user=who, on=OnList(night_id=night.id), movie_id=film.id)
        cards.append(str(added.id))
    await db.flush()
    return cards


async def _read(db: AsyncSession, who: Profile, night: MovieNightSession) -> dict:
    async with _as(db, who) as client:
        answer = await client.get(f"/api/v1/movie-night/{night.id}")
    assert answer.status_code == 200, answer.text
    return dict(answer.json())


async def _leave(db: AsyncSession, who: Profile, night: MovieNightSession) -> dict:
    return await _say(db, who, night, "cant-make-it", {"cantMakeIt": True})


async def _settle(db: AsyncSession, who: Profile, night: MovieNightSession, card: str) -> dict:
    return await _say(db, who, night, "settle", {"filmId": card})


def _person_on(night: dict, who: Profile) -> dict:
    return next(person for person in night["people"] if person["id"] == str(who.id))


async def _said_to(db: AsyncSession, who: Profile) -> list[tuple[str, str]]:
    """What ``who`` has been pushed, oldest first, invitations aside."""
    rows = await db.scalars(
        select(Notification)
        .where(
            Notification.user_id == who.id, ~Notification.dedupe_key.startswith("movie-night-inv")
        )
        .order_by(Notification.created_at_utc, Notification.id)
        .execution_options(populate_existing=True)
    )
    return [(row.title, row.body) for row in rows]


async def _titles(db: AsyncSession, who: Profile) -> list[str]:
    return [title for title, _ in await _said_to(db, who)]


async def _three(db: AsyncSession) -> tuple[Profile, Profile, Profile]:
    return await _person(db, "Craig"), await _person(db, "Mark"), await _person(db, "Sam")


# ---------------------------------------------------------------------------
# Who is in
# ---------------------------------------------------------------------------


async def test_the_first_time_somebody_opens_it_the_others_pages_are_told(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    from src.services.movie_night import deciding

    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    told: list[str] = []

    async def publish(_: AsyncSession, __: uuid.UUID, kind: str, data: dict) -> None:
        assert data == {}
        told.append(kind)

    monkeypatch.setattr(deciding, "publish", publish)

    await _read(db, mark, night)
    await _read(db, mark, night)

    assert told == ["people"]


async def test_whoever_started_it_is_told_when_somebody_cant_and_when_they_can(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    phone = await _phone(db, craig)
    night = await _night(db, craig, mark, sam)
    await _read(db, mark, night)

    await _leave(db, sam, night)
    await _leave(db, sam, night)
    await _say(db, sam, night, "cant-make-it", {"cantMakeIt": False})

    assert await _said_to(db, craig) == [
        (f"{sam.display_name} can't make it tonight", f"{mark.display_name} is still in."),
        (f"{sam.display_name} can make it after all", "Back in for tonight."),
    ]
    assert pushes.sent == [phone, phone]
    assert await _said_to(db, mark) == [], "the page says it; Craig asked"


@pytest.mark.parametrize("mark_has", ["opened it", "not opened it", "said no too"])
async def test_the_push_says_who_is_left(
    db: AsyncSession, pushes: RecordingSender, mark_has: str
) -> None:
    craig, mark, sam = await _three(db)
    night = await _night(db, craig, mark, sam)
    if mark_has == "opened it":
        await _read(db, mark, night)
    elif mark_has == "said no too":
        await _leave(db, mark, night)

    await _leave(db, sam, night)

    body = {
        "opened it": f"{mark.display_name} is still in.",
        "not opened it": f"{mark.display_name} is still in.",
        "said no too": "It's just you now. Tap to ask someone else.",
    }[mark_has]
    assert (await _said_to(db, craig))[-1] == (f"{sam.display_name} can't make it tonight", body)


async def test_when_whoever_started_it_cant_everyone_else_in_is_told(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night = await _night(db, craig, mark, sam)
    await _read(db, mark, night)

    await _leave(db, craig, night)

    assert await _said_to(db, mark) == [
        (f"{craig.display_name} can't make it tonight", f"{sam.display_name} is still in.")
    ]


# ---------------------------------------------------------------------------
# What they agree on
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Settling on it
# ---------------------------------------------------------------------------


async def _agreed(
    db: AsyncSession, *people: Profile, films: tuple[str, ...] = ("Heat", "Alien"), **more: object
) -> tuple[MovieNightSession, list[str]]:
    """A night, with ``films`` on the list to choose from."""
    night = await _night(db, *people, **more)  # type: ignore[arg-type]
    return night, await _cards(db, night, people[0], *films)


async def test_settling_closes_the_picking_and_tells_everyone_in_once(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night, (heat, alien) = await _agreed(db, craig, mark)
    db.add(MovieNightParticipant(id=uuid.uuid4(), session_id=night.id, user_id=sam.id))
    await db.flush()
    phones = [await _phone(db, person) for person in (craig, mark, sam)]
    before = utcnow()

    craigs = await _settle(db, craig, night, heat)

    settled = craigs["settled"]
    assert settled["film"]["title"] == "Heat"
    assert settled["by"] == {"id": str(craig.id), "displayName": craig.display_name}
    assert before <= datetime.fromisoformat(settled["at"]).replace(tzinfo=None) <= utcnow()
    assert craigs["match"] == settled["film"]
    assert (await _said_to(db, mark))[-1] == (
        "Tonight's film: Heat",
        f"{craig.display_name} chose it.",
    )
    assert await _titles(db, craig) == [], "whoever chose it knows"
    # Asked is coming until they say they can't (AT2), so Sam is told too.
    assert pushes.sent == [phones[1], phones[2]] or sorted(pushes.sent) == sorted(phones[1:])

    # Everyone on the night may know the film, whether or not they were in.
    assert (await _read(db, sam, night))["settled"]["film"]["title"] == "Heat"


async def test_choosing_another_film_opens_it_again_as_it_was(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, (heat, alien) = await _agreed(db, craig, mark)
    await _settle(db, craig, night, heat)

    # Anyone who is in can, not only whoever settled it.
    marks = await _say(db, mark, night, "settle", {"filmId": None})

    assert marks["settled"] is None
    assert marks["match"] is None
    assert await _titles(db, craig) == [], "the page says so; no push"

    # The same film again is not news to Mark. Another one is.
    await _settle(db, craig, night, heat)
    assert (await _titles(db, mark)).count("Tonight's film: Heat") == 1
    await _say(db, craig, night, "settle", {"filmId": None})
    await _settle(db, craig, night, alien)
    assert await _titles(db, mark) == [
        "Tonight's film: Heat",
        "Tonight's film: Alien",
    ]
    # And back to the first: the last Mark heard was the other one.
    await _say(db, craig, night, "settle", {"filmId": None})
    await _settle(db, craig, night, heat)
    assert (await _titles(db, mark))[-1] == "Tonight's film: Heat"


async def test_the_second_to_settle_is_told_which_film_it_is(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, (heat, alien) = await _agreed(db, craig, mark)
    await _settle(db, craig, night, heat)

    same = await _settle(db, mark, night, heat)
    other = await _post(db, mark, night, "settle", {"filmId": alien})

    assert same["settled"]["by"]["id"] == str(craig.id), "still Craig's tap"
    assert (other.status_code, other.json()["detail"]) == (
        409,
        "Somebody has just settled on Heat",
    )


async def test_somebody_who_cant_make_it_does_not_settle_it_and_a_stranger_cannot(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    stranger = await _person(db, "Alex")
    night, (heat, _) = await _agreed(db, craig, mark, sam)
    await _leave(db, sam, night)

    refused = await _post(db, sam, night, "settle", {"filmId": heat})

    assert (refused.status_code, refused.json()["detail"]) == (409, "Say you can make it first")
    for what, body in (
        ("settle", {"filmId": heat}),
        ("cant-make-it", {"cantMakeIt": True}),
    ):
        assert (await _post(db, stranger, night, what, body)).status_code == 404
        async with _as(db, craig) as client:
            await client.post(f"/api/v1/movie-night/{night.id}/end")
        assert (await _post(db, craig, night, what, body)).status_code == 409, "it has ended"


async def test_somebody_can_still_drop_out_once_it_is_settled(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, (heat, _) = await _agreed(db, craig, mark)
    await _settle(db, craig, night, heat)

    marks = await _leave(db, mark, night)

    assert marks["settled"]["film"]["title"] == "Heat", "the film stands"
    assert (await _said_to(db, craig))[-1] == (
        f"{mark.display_name} can't make it tonight",
        "It's just you now. Tap to ask someone else.",
    )


async def test_a_night_for_a_day_to_come_says_which(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, (heat,) = await _agreed(
        db, craig, mark, films=("Heat",), planned=datetime(2031, 12, 26, 20)
    )

    await _settle(db, craig, night, heat)
    await _leave(db, mark, night)

    assert (await _titles(db, mark))[-1] == "Film for Fri 26 Dec: Heat"
    assert (await _titles(db, craig))[-1] == f"{mark.display_name} can't make it on Fri 26 Dec"


# -- what becomes of telling them -------------------------------------------


async def _quiet(db: AsyncSession, who: Profile) -> None:
    preference = await get_or_create_preferences(db, who.id)
    preference.quiet_hours_timezone = "Europe/London"
    preference.quiet_hours_start, preference.quiet_hours_end = time(22), time(7)
    await db.flush()


async def test_the_page_says_whether_the_others_know_the_film(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night, (heat, _) = await _agreed(db, craig, mark, sam)
    await _phone(db, mark)

    craigs = await _settle(db, craig, night, heat)

    marks, sams = _told(craigs, mark), _told(craigs, sam)
    assert marks is not None and (marks["state"], marks["why"]) == ("told", None)
    assert sams == {"state": "notTold", "at": None, "why": "noPhone"}
    assert _told(craigs, craig) is None, "his own tap"

    # Sam has no phone for it, but has it open: that is knowing.
    await _read(db, sam, night)
    sams = _told(await _read(db, craig, night), sam)
    assert sams is not None and sams["state"] == "told"


async def test_tonights_film_is_not_held_for_the_morning(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """Settled at half past ten, with Mark's quiet hours from ten: at seven it would be no use."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, (heat, _) = await _agreed(db, craig, mark)
    await _phone(db, mark)
    await _quiet(db, mark)
    late = datetime(2031, 1, 15, 22, 30)

    await settle(db, session=night, user=craig, film_id=uuid.UUID(heat), now=late)

    push = await db.scalar(
        select(Notification).where(
            Notification.user_id == mark.id, Notification.title == "Tonight's film: Heat"
        )
    )
    assert push is not None
    assert (push.status, push.suppressed_reason) == ("suppressed", "too_late")
    # Why it was too late, so the page can say whose quiet hours stopped it.
    assert push.deferred_reason == "quiet_hours"
    assert _told(await _read(db, craig, night), mark) == {
        "state": "notTold",
        "at": None,
        "why": "quietHours",
    }


async def test_word_held_for_a_planned_night_is_withdrawn_when_it_stops_being_so(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    late = datetime(2031, 1, 15, 22, 30)
    night, (heat, _) = await _agreed(db, craig, mark, planned=late + timedelta(days=3))
    await _quiet(db, mark)
    await settle(db, session=night, user=craig, film_id=uuid.UUID(heat), now=late)
    held = await db.scalar(
        select(Notification).where(
            Notification.user_id == mark.id, Notification.title.startswith("Film for")
        )
    )
    assert held is not None
    assert (held.status, held.deliver_after_utc) == ("queued", datetime(2031, 1, 16, 7))

    await choose_another(db, session=night, user=craig, now=late + timedelta(minutes=5))

    await db.refresh(held)
    assert (held.status, held.suppressed_reason) == ("suppressed", "withdrawn")
    # Settled on again, it is said again: they never heard the first.
    await settle(
        db, session=night, user=craig, film_id=uuid.UUID(heat), now=late + timedelta(hours=1)
    )
    waiting = await db.scalar(
        select(func.count(Notification.id)).where(
            Notification.user_id == mark.id,
            Notification.title.startswith("Film for"),
            Notification.status == "queued",
        )
    )
    assert waiting == 1


@pytest.mark.parametrize(
    ("planned", "now", "until", "day"),
    [
        # Nothing planned: that evening, until six the next morning.
        (None, datetime(2031, 1, 15, 20), datetime(2031, 1, 16, 6), "tonight"),
        # Past midnight it is still the same night.
        (None, datetime(2031, 1, 16, 1), datetime(2031, 1, 16, 6), "tonight"),
        # Six in London is five in UTC in the summer.
        (None, datetime(2031, 7, 15, 20), datetime(2031, 7, 16, 5), "tonight"),
        (
            datetime(2031, 1, 18, 20),
            datetime(2031, 1, 15, 20),
            datetime(2031, 1, 19, 6),
            "Sat 18 Jan",
        ),
        (datetime(2031, 1, 15, 21), datetime(2031, 1, 15, 9), datetime(2031, 1, 16, 6), "tonight"),
    ],
)
async def test_word_of_a_night_is_worth_having_until_the_morning_after_it(
    planned: datetime | None, now: datetime, until: datetime, day: str
) -> None:
    night = MovieNightSession(planned_start_utc=planned)
    assert worth_having_by(night, now) == until
    assert day_words(night, now) == day


async def test_somebody_asked_once_it_is_settled_is_told_the_film(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night, (heat, _) = await _agreed(db, craig, mark)
    await _settle(db, craig, night, heat)

    sent = await _say(db, craig, night, "send", {"userIds": [str(sam.id)]})

    assert sent["settled"] is not None
    ask = await db.scalar(select(Notification).where(Notification.user_id == sam.id))
    assert ask is not None and ask.body == "The film is Heat. Tap to open it."
    await db.execute(update(Movie).values(poster_path="/" + Movie.title + ".jpg"))
    await db.commit()
    (invite,) = (await _home(db, sam))["nightInvites"]
    assert invite["settledOn"] == "Heat"
    # Its own poster, not those of the first films on a list nobody is picking from any more.
    assert len(invite["posters"]) == 1 and invite["posters"][0].startswith("/Heat")


# ---------------------------------------------------------------------------
# Home, the diary, and a night that is over
# ---------------------------------------------------------------------------


async def test_home_says_where_the_night_has_got_to(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    heat, _ = await _cards(db, night, craig, "Heat", "Alien")
    await _read(db, mark, night)

    async def state() -> tuple[str, str | None, int]:
        card = (await _home(db, craig))["nightInProgress"]
        return card["state"], card["matchTitle"], card["films"]

    assert await state() == ("choosing", None, 2)
    await _settle(db, mark, night, heat)
    assert await state() == ("settled", "Heat", 2)


async def test_a_night_you_cant_make_is_nowhere_on_home_until_you_can(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    tonight = await _start(db, craig, mark, sam)
    later = await _start(
        db, craig, mark, sam, plannedStart=(utcnow() + timedelta(days=2)).isoformat() + "Z"
    )
    nights = [await db.get(MovieNightSession, uuid.UUID(n["id"])) for n in (tonight, later)]

    for night in nights:
        assert night is not None
        # Answered from Home: that is not opening it.
        marks = await _leave(db, mark, night)
        assert _person_on(marks, mark)["lastSeen"] is None
    home = await _home(db, mark)
    assert (home["nightInvites"], home["nightInProgress"], home["nextScreening"]) == (
        [],
        None,
        None,
    )
    (first, _) = (await _home(db, sam))["nightInvites"]
    assert first["withNames"] == [], "Sam reads who is coming"
    craigs = await _home(db, craig)
    assert craigs["nightInProgress"]["withNames"] == [sam.display_name]
    assert craigs["nextScreening"]["withNames"] == [sam.display_name]

    assert nights[0] is not None
    await _say(db, mark, nights[0], "cant-make-it", {"cantMakeIt": False})
    assert [i["sessionId"] for i in (await _home(db, mark))["nightInvites"]] == [tonight["id"]]


async def test_the_next_screening_says_once_its_film_is_settled(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, (heat,) = await _agreed(
        db, craig, mark, films=("Heat",), planned=utcnow() + timedelta(days=2)
    )

    async def said() -> tuple[str | None, bool]:
        screening = (await _home(db, craig))["nextScreening"]
        return screening["matchTitle"], screening["settled"]

    assert await said() == (None, False)
    await _settle(db, craig, night, heat)
    assert await said() == ("Heat", True)
