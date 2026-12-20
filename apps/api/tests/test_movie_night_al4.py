"""AL4 (#422): who's in. A match is a film picked by everyone who is in, and somebody says which.

**What this proves:** you are in once you start a night, open it or pick, and out when you can't
make it; a match needs everyone who is in, at least two of them, and nobody else; every film
agreed on is listed and a pick taken back takes its film out; "Watch this tonight" closes the
picking, tells everyone in once, and can be undone; nobody's picks are told until everyone in has
finished with nothing agreed; and each of those reads the same on Home.

Two people doing any of it in the same instant need two transactions, so those cases are in
`test_movie_night_concurrency.py`.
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
from src.models.watch_log import WatchLog
from src.services.movie_night import sessions as night_sessions
from src.services.movie_night.deciding import choose_another, opened, settle
from src.services.movie_night.sessions import day_words, record_vote, worth_having_by
from src.services.notifications import get_or_create_preferences
from tests.test_movie_night_ae10 import _film, _night, _reload
from tests.test_movie_night_al2 import _add, _list, _read
from tests.test_movie_night_al2 import _tmdb as _tmdb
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


async def _pick(
    db: AsyncSession, who: Profile, night: MovieNightSession, *cards: str, liked: bool = True
) -> dict:
    """``who`` picks each card, or takes each back; the last answer."""
    said: dict = {}
    for card in cards:
        said = await _say(db, who, night, "votes", {"suggestionId": card, "liked": liked})
    return said


async def _cards(db: AsyncSession, night: MovieNightSession, who: Profile, *titles: str) -> list:
    """Films on the night that nobody has picked: ``who`` adds each and takes the pick back."""
    cards = []
    for title in titles:
        film = await _film(db, title)
        # As it is worded here: the helper makes each title its own.
        film.title = title
        await db.flush()
        added = await _add(db, who, night, movieId=str(film.id))
        cards.append(added["addedId"])
    await _pick(db, who, night, *cards, liked=False)
    return cards


async def _finish(db: AsyncSession, who: Profile, night: MovieNightSession) -> dict:
    return await _say(db, who, night, "done", {"done": True})


async def _leave(db: AsyncSession, who: Profile, night: MovieNightSession) -> dict:
    return await _say(db, who, night, "cant-make-it", {"cantMakeIt": True})


async def _settle(db: AsyncSession, who: Profile, night: MovieNightSession, card: str) -> dict:
    return await _say(db, who, night, "settle", {"suggestionId": card})


def _films(night: dict) -> list[str]:
    return [film["title"] for film in night["matches"]]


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


async def test_somebody_who_never_looked_does_not_stop_a_match(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """It used to need everyone who had been asked: one person away stopped everybody else."""
    craig, mark, sam = await _three(db)
    night = await _night(db, craig, mark, sam)
    (heat,) = await _cards(db, night, craig, "Heat")

    await _pick(db, craig, night, heat)
    voted = await _pick(db, mark, night, heat)

    assert voted["match"]["title"] == "Heat"
    after = await _read(db, mark, night)
    assert _films(after) == ["Heat"]
    assert [person["isIn"] for person in after["people"]] == [True, True, False]
    assert await _titles(db, craig) == ["It's a match — Heat"]
    assert await _titles(db, sam) == [], "Sam has not opened it, and is not told of it"


async def test_whoever_started_it_is_in_before_they_open_it(db: AsyncSession) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)

    marks = await _read(db, mark, night)

    assert _person_on(marks, craig)["isIn"] is True
    assert _person_on(marks, mark)["isIn"] is True


async def test_opening_it_puts_you_in_and_a_match_made_without_you_waits_for_you(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night = await _night(db, craig, mark, sam)
    (heat,) = await _cards(db, night, craig, "Heat")
    await _pick(db, craig, night, heat)
    await _pick(db, mark, night, heat)

    sams = await _read(db, sam, night)

    assert (sams["match"], sams["matches"], sams["lapsed"]) == (None, [], [])
    craigs = await _read(db, craig, night)
    assert (craigs["match"], craigs["matches"], craigs["lapsed"]) == (None, [], ["Heat"])
    assert (await _reload(db, night)).matched_suggestion_id is None

    # Sam likes it too: all three, so it is a match again. Only Sam has not heard of it.
    await _pick(db, sam, night, heat)
    craigs = await _read(db, craig, night)
    assert (_films(craigs), craigs["lapsed"]) == (["Heat"], [])
    assert await _titles(db, craig) == ["It's a match — Heat"], "told once"
    assert await _titles(db, sam) == ["It's a match — Heat"]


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
    await _list(db, mark, night)

    assert told == ["people"]


async def test_somebody_who_cant_make_it_is_out_and_the_rest_may_already_agree(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night = await _night(db, craig, mark, sam)
    (heat,) = await _cards(db, night, craig, "Heat")
    await _read(db, sam, night)
    await _pick(db, craig, night, heat)
    await _pick(db, mark, night, heat)
    assert (await _read(db, craig, night))["matches"] == []

    sams = await _leave(db, sam, night)

    assert _person_on(sams, sam) | {"isIn": False, "cantMakeIt": True} == _person_on(sams, sam)
    assert (sams["match"], sams["matches"]) == (None, []), "not theirs to know: they may come back"
    craigs = await _read(db, craig, night)
    assert _films(craigs) == ["Heat"]
    # One push says both, to each of the two still in.
    body = (
        f"{sam.display_name} can't make it, and everyone still in picked it. Tap to settle on it."
    )
    assert await _said_to(db, craig) == [("It's a match — Heat", body)]
    assert await _said_to(db, mark) == [("It's a match — Heat", body)]


async def test_taking_it_back_puts_you_in_again_with_the_picks_you_had(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night = await _night(db, craig, mark, sam)
    heat, alien = await _cards(db, night, craig, "Heat", "Alien")
    for person, picks in ((craig, (heat, alien)), (mark, (heat, alien)), (sam, (alien,))):
        await _pick(db, person, night, *picks)
    assert _films(await _read(db, craig, night)) == ["Alien"]
    await _leave(db, sam, night)
    assert sorted(_films(await _read(db, craig, night))) == ["Alien", "Heat"]

    sams = await _say(db, sam, night, "cant-make-it", {"cantMakeIt": False})

    assert _films(sams) == ["Alien"]
    assert _person_on(sams, sam)["added"] == 1
    craigs = await _read(db, craig, night)
    assert (_films(craigs), craigs["lapsed"]) == (["Alien"], ["Heat"])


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
        "not opened it": f"{mark.display_name} hasn't opened it yet.",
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
        (f"{craig.display_name} can't make it tonight", f"{sam.display_name} hasn't opened it yet.")
    ]
    assert await _said_to(db, sam) == [], "Sam has not looked yet, and is asked on Home"


async def test_picking_or_adding_a_film_puts_you_in_again_and_leaves_you_finished(
    db: AsyncSession,
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    (heat,) = await _cards(db, night, craig, "Heat")

    await _leave(db, mark, night)
    await _pick(db, mark, night, heat)
    marks = _person_on(await _read(db, mark, night), mark)
    assert (marks["isIn"], marks["cantMakeIt"], marks["doneAt"]) == (True, False, None)

    # Finished is finished until they say "Pick more": a film put forward since can be picked, and
    # one of their own added, without everyone waiting for them again.
    finished = _person_on(await _finish(db, mark, night), mark)["doneAt"]
    assert finished is not None
    await _add(db, mark, night, movieId=str((await _film(db, "Another idea")).id))
    (since,) = await _cards(db, night, craig, "Put forward since")
    await _pick(db, mark, night, since)
    marks = _person_on(await _read(db, mark, night), mark)
    assert (marks["doneAt"], marks["added"]) == (finished, 3)
    assert _person_on(await _say(db, mark, night, "done", {"done": False}), mark)["doneAt"] is None


# ---------------------------------------------------------------------------
# What they agree on
# ---------------------------------------------------------------------------


async def test_every_film_agreed_on_is_listed_and_a_pick_taken_back_takes_its_film_out(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """Only the latest used to be kept, and taking a pick back left it there."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    cards = await _cards(db, night, craig, "Heat", "Alien", "Jaws")
    await _pick(db, craig, night, *cards)
    await _pick(db, mark, night, *cards)

    craigs = await _read(db, craig, night)
    assert _films(craigs) == ["Jaws", "Alien", "Heat"], "the latest first"
    assert craigs["match"] == craigs["matches"][0]
    assert await _titles(db, craig) == ["It's a match — Heat"], "one push, while one stands"

    await _pick(db, mark, night, cards[2], liked=False)

    craigs = await _read(db, craig, night)
    assert _films(craigs) == ["Alien", "Heat"]
    assert (craigs["match"]["title"], craigs["lapsed"]) == ("Alien", ["Jaws"])
    marks = await _read(db, mark, night)
    assert (_films(marks), marks["lapsed"]) == (["Alien", "Heat"], []), "Mark took it back"


async def test_a_second_match_is_pushed_once_the_first_has_gone(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    # Neither is owned: they have no film id between them to tell them apart.
    first = (await _add(db, craig, night, tmdbId=991_001, title="First idea"))["addedId"]
    second = (await _add(db, craig, night, tmdbId=991_002, title="Second idea"))["addedId"]
    await _pick(db, mark, night, first)
    await _pick(db, mark, night, first, liked=False)
    assert (await _read(db, mark, night))["matches"] == []

    await _pick(db, mark, night, second)

    assert await _titles(db, craig) == ["It's a match — First idea", "It's a match — Second idea"]


async def test_somebody_who_is_not_in_is_never_told_what_the_others_agree_on(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night = await _night(db, craig, mark, sam)
    (heat,) = await _cards(db, night, craig, "Heat")
    await _pick(db, craig, night, heat)
    await _pick(db, mark, night, heat)

    async with _as(db, sam) as client:
        listed = (await client.get("/api/v1/movie-night")).json()["items"]
    (sams,) = [item for item in listed if item["id"] == str(night.id)]
    assert (sams["match"], sams["matches"], sams["closest"]) == (None, [], None)
    async with _as(db, craig) as client:
        listed = (await client.get("/api/v1/movie-night")).json()["items"]
    (craigs,) = [item for item in listed if item["id"] == str(night.id)]
    assert craigs["match"]["title"] == "Heat"


async def test_one_person_never_matches_alone_when_the_others_cant(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    (heat,) = await _cards(db, night, craig, "Heat")
    await _pick(db, craig, night, heat)
    await _pick(db, mark, night, heat)

    await _leave(db, mark, night)

    craigs = await _read(db, craig, night)
    assert (craigs["matches"], craigs["lapsed"]) == ([], ["Heat"])
    assert (await _post(db, craig, night, "settle", {"suggestionId": heat})).status_code == 409


# ---------------------------------------------------------------------------
# Settling on it
# ---------------------------------------------------------------------------


async def _agreed(
    db: AsyncSession, *people: Profile, films: tuple[str, ...] = ("Heat", "Alien"), **more: object
) -> tuple[MovieNightSession, list[str]]:
    """A night on which everyone has picked every one of ``films``."""
    night = await _night(db, *people, **more)  # type: ignore[arg-type]
    cards = await _cards(db, night, people[0], *films)
    for person in people:
        await _pick(db, person, night, *cards)
    return night, cards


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
    assert (craigs["matches"], craigs["closest"]) == ([], None), "there is one film now"
    assert (await _said_to(db, mark))[-1] == (
        "Tonight's film: Heat",
        f"{craig.display_name} settled on it, so picking is closed.",
    )
    assert await _titles(db, craig) == ["It's a match — Heat"], "whoever settled it knows"
    assert await _titles(db, sam) == [], "not in"
    assert pushes.sent == [phones[1]]

    for who in (craig, mark):
        for what, body in (
            ("votes", {"suggestionId": alien, "liked": False}),
            ("done", {"done": True}),
            ("suggestions", {"tmdbId": 991_003, "title": "Too late"}),
        ):
            answer = await _post(db, who, night, what, body)
            assert answer.status_code == 409, what
            assert answer.json()["detail"] == "The film is settled, so picking is closed"
    # Everyone on the night may know the film, whether or not they were in.
    assert (await _read(db, sam, night))["settled"]["film"]["title"] == "Heat"


async def test_choosing_another_film_opens_it_again_as_it_was(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, (heat, alien) = await _agreed(db, craig, mark)
    await _settle(db, craig, night, heat)

    # Anyone who is in can, not only whoever settled it.
    marks = await _say(db, mark, night, "settle", {"suggestionId": None})

    assert marks["settled"] is None
    assert sorted(_films(marks)) == ["Alien", "Heat"]
    assert await _titles(db, craig) == ["It's a match — Heat"], "the page says so; no push"

    # The same film again is not news to Mark. Another one is.
    await _settle(db, craig, night, heat)
    assert (await _titles(db, mark)).count("Tonight's film: Heat") == 1
    await _say(db, craig, night, "settle", {"suggestionId": None})
    await _settle(db, craig, night, alien)
    assert await _titles(db, mark) == [
        "It's a match — Heat",
        "Tonight's film: Heat",
        "Tonight's film: Alien",
    ]
    # And back to the first: the last Mark heard was the other one.
    await _say(db, craig, night, "settle", {"suggestionId": None})
    await _settle(db, craig, night, heat)
    assert (await _titles(db, mark))[-1] == "Tonight's film: Heat"


async def test_the_second_to_settle_is_told_which_film_it_is(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, (heat, alien) = await _agreed(db, craig, mark)
    await _settle(db, craig, night, heat)

    same = await _settle(db, mark, night, heat)
    other = await _post(db, mark, night, "settle", {"suggestionId": alien})

    assert same["settled"]["by"]["id"] == str(craig.id), "still Craig's tap"
    assert (other.status_code, other.json()["detail"]) == (
        409,
        "Somebody has just settled on Heat",
    )


async def test_only_a_film_everyone_in_has_picked_can_be_settled_on(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    heat, alien = await _cards(db, night, craig, "Heat", "Alien")
    await _pick(db, craig, night, heat, alien)
    await _pick(db, mark, night, heat)
    elsewhere, (theirs,) = await _agreed(db, craig, mark, films=("On another night",))

    for card in (alien, theirs, str(uuid.uuid4())):
        refused = await _post(db, craig, night, "settle", {"suggestionId": card})
        assert refused.status_code == 409
        assert refused.json()["detail"] == (
            "Somebody has changed their picks, so that film is not agreed any more"
        )
    assert (await _post(db, craig, night, "settle", {})).status_code == 422, "say which, or null"
    assert (await _reload(db, night)).settled_suggestion_id is None
    assert (await _reload(db, elsewhere)).settled_suggestion_id is None


async def test_somebody_who_cant_make_it_does_not_settle_it_and_a_stranger_cannot(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    stranger = await _person(db, "Alex")
    night, (heat, _) = await _agreed(db, craig, mark, sam)
    await _leave(db, sam, night)

    refused = await _post(db, sam, night, "settle", {"suggestionId": heat})

    assert (refused.status_code, refused.json()["detail"]) == (409, "Say you can make it first")
    for what, body in (
        ("settle", {"suggestionId": heat}),
        ("done", {"done": True}),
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

    await settle(db, session=night, user=craig, suggestion_id=uuid.UUID(heat), now=late)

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
    await settle(db, session=night, user=craig, suggestion_id=uuid.UUID(heat), now=late)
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
        db, session=night, user=craig, suggestion_id=uuid.UUID(heat), now=late + timedelta(hours=1)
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


async def test_a_match_is_not_on_an_invitation(db: AsyncSession, pushes: RecordingSender) -> None:
    craig, mark, sam = await _three(db)
    await _agreed(db, craig, mark)
    night = await db.scalar(
        select(MovieNightSession).where(MovieNightSession.created_by == craig.id)
    )
    assert night is not None
    await _say(db, craig, night, "send", {"userIds": [str(sam.id)]})

    (invite,) = (await _home(db, sam))["nightInvites"]
    assert invite["settledOn"] is None
    assert "Heat" not in str(invite) and "Alien" not in str(invite)


# ---------------------------------------------------------------------------
# Finished, and what came closest
# ---------------------------------------------------------------------------


async def test_nobodys_picks_are_told_until_everyone_in_has_finished(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    heat, alien = await _cards(db, night, craig, "Heat", "Alien")
    await _pick(db, craig, night, heat)
    await _pick(db, mark, night, alien)

    craigs = await _finish(db, craig, night)
    assert _person_on(craigs, craig)["doneAt"] is not None
    assert craigs["closest"] is None, "Mark is still choosing"
    assert await _titles(db, craig) == []

    marks = await _finish(db, mark, night)

    assert [
        (near["film"]["title"], [person["id"] for person in near["pickedBy"]])
        for near in marks["closest"]
    ] == [("Alien", [str(mark.id)]), ("Heat", [str(craig.id)])]
    # Craig had put his phone down; Mark is looking at it.
    assert await _said_to(db, craig) == [
        ("No match yet", "Everyone who's in has finished picking. Tap to see what came closest.")
    ]
    assert await _titles(db, mark) == []

    # Picking more hides them again, and what it leads to is a match like any other.
    craigs = await _say(db, craig, night, "done", {"done": False})
    assert craigs["closest"] is None
    assert (await _read(db, mark, night))["closest"] is None
    voted = await _pick(db, craig, night, alien)
    assert voted["match"]["title"] == "Alien"


async def test_the_film_most_of_them_picked_comes_closest_and_can_be_settled_on(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night = await _night(db, craig, mark, sam)
    heat, alien, jaws = await _cards(db, night, craig, "Heat", "Alien", "Jaws")
    await _pick(db, craig, night, heat, jaws)
    await _pick(db, mark, night, jaws)
    await _pick(db, sam, night, alien)
    for person in (craig, mark):
        await _finish(db, person, night)
    refused = await _post(db, craig, night, "settle", {"suggestionId": jaws})
    assert refused.status_code == 409, "Sam is still choosing"

    sams = await _finish(db, sam, night)

    (near,) = sams["closest"]
    assert near["film"]["title"] == "Jaws"
    assert [person["id"] for person in near["pickedBy"]] == [str(craig.id), str(mark.id)]
    assert sams["matches"] == []
    refused = await _post(db, sam, night, "settle", {"suggestionId": heat})
    assert refused.status_code == 409, "not one of the closest"
    assert (await _settle(db, sam, night, jaws))["settled"]["film"]["title"] == "Jaws"


async def test_everyone_finished_and_nobody_picked_a_thing(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    await _finish(db, craig, night)

    marks = await _finish(db, mark, night)

    assert marks["closest"] == []
    assert await _said_to(db, craig) == [
        ("No match yet", "Everyone who's in has finished, and nobody picked a film.")
    ]


async def test_somebody_leaving_can_be_what_everyone_was_waiting_for(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night = await _night(db, craig, mark, sam)
    heat, alien = await _cards(db, night, craig, "Heat", "Alien")
    await _read(db, sam, night)
    await _pick(db, craig, night, heat)
    await _pick(db, mark, night, alien)
    await _finish(db, craig, night)
    await _finish(db, mark, night)

    sams = await _leave(db, sam, night)

    assert sams["closest"] is None, "not theirs to know"
    assert len((await _read(db, craig, night))["closest"]) == 2
    body = (
        f"{sam.display_name} can't make it, and everyone still in has finished picking. "
        "Tap to see what came closest."
    )
    assert await _said_to(db, craig) == [("No match yet", body)]
    assert await _said_to(db, mark) == [("No match yet", body)]


async def test_one_person_finishing_alone_shows_nothing(db: AsyncSession) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    await _cards(db, night, craig, "Heat")

    craigs = await _finish(db, craig, night)

    assert craigs["closest"] is None


async def test_somebody_who_went_quiet_need_not_be_waited_for(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night = await _night(db, craig, mark, sam)
    heat, alien = await _cards(db, night, craig, "Heat", "Alien")
    await _pick(db, craig, night, heat)
    await _pick(db, mark, night, heat)
    await opened(db, session=night, user=sam, now=utcnow() - timedelta(minutes=20))
    for_sam = {"done": True, "userId": str(sam.id)}

    refused = await _post(db, craig, night, "done", for_sam)
    assert (refused.status_code, refused.json()["detail"]) == (409, "Finish picking yourself first")
    await _finish(db, mark, night)
    await _finish(db, craig, night)

    craigs = await _say(db, craig, night, "done", for_sam)

    assert _person_on(craigs, sam)["doneAt"] is not None
    (near,) = craigs["closest"]
    assert near["film"]["title"] == "Heat"
    assert [person["id"] for person in near["pickedBy"]] == [str(craig.id), str(mark.id)]

    # Sam comes back, and has as much of a say as ever.
    assert (await _read(db, sam, night))["closest"] is not None
    assert (await _say(db, sam, night, "done", {"done": False}))["closest"] is None
    await _pick(db, sam, night, alien)
    craigs = await _read(db, craig, night)
    assert (_person_on(craigs, sam)["doneAt"], craigs["closest"]) == (None, None)


@pytest.mark.parametrize("why", ["has it open now", "never opened it", "is not on it"])
async def test_who_cannot_be_finished_for(
    db: AsyncSession, pushes: RecordingSender, why: str
) -> None:
    craig, mark, sam = await _three(db)
    stranger = await _person(db, "Alex")
    night = await _night(db, craig, mark, sam)
    await _read(db, mark, night)
    await _finish(db, craig, night)
    who = {"has it open now": mark, "never opened it": sam, "is not on it": stranger}[why]

    refused = await _post(db, craig, night, "done", {"done": True, "userId": str(who.id)})

    assert (refused.status_code, refused.json()["detail"]) == (
        409,
        "They are choosing now" if why == "has it open now" else "They are not in this movie night",
    )


# ---------------------------------------------------------------------------
# Home, the diary, and a night that is over
# ---------------------------------------------------------------------------


async def test_home_says_where_the_night_has_got_to(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    heat, alien = await _cards(db, night, craig, "Heat", "Alien")
    await _read(db, mark, night)

    async def state() -> tuple[str, str | None]:
        card = (await _home(db, craig))["nightInProgress"]
        return card["state"], card["matchTitle"]

    assert await state() == ("choosing", None)
    await _pick(db, craig, night, heat)
    await _finish(db, craig, night)
    assert await state() == ("done", None)
    await _finish(db, mark, night)
    assert await state() == ("closest", None)
    await _pick(db, mark, night, heat)
    assert await state() == ("match", "Heat")
    await _settle(db, mark, night, heat)
    assert await state() == ("settled", "Heat")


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

    async def said() -> tuple[str, bool]:
        screening = (await _home(db, craig))["nextScreening"]
        return screening["matchTitle"], screening["settled"]

    assert await said() == ("Heat", False)
    await _settle(db, craig, night, heat)
    assert await said() == ("Heat", True)


async def test_logging_it_is_for_the_film_settled_on_and_the_people_who_were_in(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night, (heat, _) = await _agreed(db, craig, mark)
    db.add(MovieNightParticipant(id=uuid.uuid4(), session_id=night.id, user_id=sam.id))
    await db.flush()
    await _settle(db, craig, night, heat)

    logged = await _say(db, mark, night, "log", {})

    assert logged["settled"]["film"]["loggedAt"] is not None
    film = uuid.UUID(logged["settled"]["film"]["movieId"])
    viewers = await db.scalars(select(WatchLog.user_id).where(WatchLog.movie_id == film))
    assert set(viewers) == {craig.id, mark.id}
    refused = await _post(db, craig, night, "settle", {"suggestionId": None})
    assert (refused.status_code, refused.json()["detail"]) == (
        409,
        "That film has been logged as watched",
    )


async def test_a_night_that_is_over_keeps_every_film_it_agreed_on(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark, sam = await _three(db)
    night, _ = await _agreed(db, craig, mark)
    db.add(MovieNightParticipant(id=uuid.uuid4(), session_id=night.id, user_id=sam.id))
    await db.flush()
    async with _as(db, craig) as client:
        ended = (await client.post(f"/api/v1/movie-night/{night.id}/end")).json()

    assert (ended["match"]["title"], _films(ended)) == ("Alien", ["Alien", "Heat"])
    assert (ended["closest"], ended["lapsed"]) == (None, [])
    sams = await _read(db, sam, night)
    assert (sams["match"]["title"], sams["matches"]) == ("Alien", [])
    assert _person_on(sams, sam)["isIn"] is True, "it says only that Sam has looked"


async def test_a_match_from_before_al4_still_shows(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """Nothing is backfilled. What the night remembered is what it still says."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, (heat, _) = await _agreed(db, craig, mark)
    row = await _reload(db, night)
    row.matched_suggestion_id = uuid.UUID(heat)
    row.status, row.ended_at_utc = "ended", utcnow()
    await db.flush()

    craigs = await _read(db, craig, night)
    assert craigs["match"]["title"] == "Heat"


async def test_the_live_events_name_no_film_and_nobody(
    db: AsyncSession, pushes: RecordingSender, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Somebody who can't make it may still be listening. Each phone reads the night again."""
    from src.services.movie_night import deciding

    said: list[tuple[str, dict]] = []

    async def publish(_: AsyncSession, __: uuid.UUID, kind: str, data: dict) -> None:
        said.append((kind, data))

    monkeypatch.setattr(night_sessions, "publish", publish)
    monkeypatch.setattr(deciding, "publish", publish)
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, (heat, _) = await _agreed(db, craig, mark)
    await _settle(db, craig, night, heat)
    await _leave(db, mark, night)

    kinds = {kind for kind, _ in said}
    assert {"vote", "match", "settled", "people"} <= kinds
    assert all(data == {} for kind, data in said if kind != "suggestion")


async def test_a_pick_by_a_service_caller_is_refused_once_settled(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    """The rule is the service's, read with the night held, not only the route's."""
    from src.models.movie_night import MovieNightSuggestion

    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night, (heat, alien) = await _agreed(db, craig, mark)
    await _settle(db, craig, night, heat)
    card = await db.get(MovieNightSuggestion, uuid.UUID(alien))
    assert card is not None

    with pytest.raises(night_sessions.NightRefused):
        await record_vote(db, session=night, user=mark, suggestion=card, liked=False)
