"""AL2 (#422): films first. Adding a film is picking it, and the list opens on people's ideas.

**What this proves:** a film somebody adds is their pick, written with it, so it can complete a
match and tells everyone when it does; adding one already put forward is agreeing with it,
however the film is named; the list reads people's ideas first, newest at the top, then the
night's ten in the order they were dealt; and ideas from before this are left alone.

The two-at-once cases need two transactions, so they are in `test_movie_night_concurrency.py`.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.main import app
from src.models.movie_night import MovieNightSession, MovieNightSuggestion
from src.models.notification import Notification
from src.models.profile import Profile
from src.routers.movies import get_tmdb_client
from src.services.movie_night import sessions as night_sessions
from src.services.movie_night.deal import DEAL_SIZE, dealt_films
from src.services.movie_night.sessions import add_suggestion, ensure_seeded, record_vote
from tests.test_movie_night_ae10 import _film, _genre, _night, _reload
from tests.test_movie_night_send import RecordingSender, _as, _person, _phone
from tests.test_movie_night_send import _clear_overrides as _clear_overrides
from tests.test_movie_night_send import db as db
from tests.test_movie_night_send import pushes as pushes


class _NoTmdb:
    """Nothing to look up: a film nobody owns keeps what was captured when it was added."""

    async def get_movie_full(self, tmdb_id: int) -> None:
        raise RuntimeError(f"no TMDB here for {tmdb_id}")

    async def get_watch_providers(self, *_: object, **__: object) -> None:
        raise RuntimeError("no TMDB here")


@pytest.fixture(autouse=True)
def _tmdb() -> None:
    async def override() -> AsyncIterator[_NoTmdb]:
        yield _NoTmdb()

    app.dependency_overrides[get_tmdb_client] = override


async def _add(db: AsyncSession, who: Profile, night: MovieNightSession, **film: object) -> dict:
    async with _as(db, who) as client:
        answer = await client.post(f"/api/v1/movie-night/{night.id}/suggestions", json=film)
    assert answer.status_code == 201, answer.text
    return dict(answer.json())


async def _list(db: AsyncSession, who: Profile, night: MovieNightSession) -> list[dict]:
    async with _as(db, who) as client:
        answer = await client.get(f"/api/v1/movie-night/{night.id}/candidates")
    assert answer.status_code == 200, answer.text
    return list(answer.json()["items"])


async def _read(db: AsyncSession, who: Profile, night: MovieNightSession) -> dict:
    async with _as(db, who) as client:
        answer = await client.get(f"/api/v1/movie-night/{night.id}")
    assert answer.status_code == 200, answer.text
    return dict(answer.json())


async def test_adding_a_film_is_picking_it(db: AsyncSession) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    film = await _film(db, "An idea")

    answer = await _add(db, craig, night, movieId=str(film.id))

    top = answer["items"][0]
    assert answer["addedId"] == top["suggestionId"]
    assert (top["movieId"], top["myVote"]) == (str(film.id), True)
    # Whose idea it is, by name and by who they are, so the list can say "Your idea".
    assert (top["suggestedBy"], top["suggestedById"]) == (craig.display_name, str(craig.id))
    people = {person["id"]: person["added"] for person in (await _read(db, craig, night))["people"]}
    assert people == {str(craig.id): 1, str(mark.id): 0}
    # Mark sees the film and whose it is, never that Craig has picked it (#157).
    marks = (await _list(db, mark, night))[0]
    assert (marks["suggestedById"], marks["myVote"]) == (str(craig.id), None)
    said = {key for key in marks if "pick" in key.lower() or "vote" in key.lower()}
    assert said == {"myVote", "imdbVotes"}, "his own pick and IMDb's count, nobody else's pick"


async def test_a_list_only_read_names_no_film_just_added(db: AsyncSession) -> None:
    craig = await _person(db, "Craig")
    night = await _night(db, craig)
    await _add(db, craig, night, movieId=str((await _film(db, "An idea")).id))

    async with _as(db, craig) as client:
        answer = (await client.get(f"/api/v1/movie-night/{night.id}/candidates")).json()
    assert answer["addedId"] is None


async def test_adding_a_film_everyone_else_picked_is_a_match_told_to_everyone(
    db: AsyncSession, pushes: RecordingSender
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    phones = [await _phone(db, craig), await _phone(db, mark)]
    genre = _genre()
    film = await _film(db, "On both minds", genre=genre)
    night = await _night(db, craig, mark, filters={"genre": genre})
    dealt = next(card for card in await _list(db, mark, night) if card["movieId"] == str(film.id))
    async with _as(db, mark) as client:
        await client.post(
            f"/api/v1/movie-night/{night.id}/votes",
            json={"suggestionId": dealt["suggestionId"], "liked": True},
        )
    assert pushes.sent == []

    # Craig thinks of the same film and adds it, where he used to have to find and pick it too.
    await _add(db, craig, night, movieId=str(film.id))

    assert sorted(pushes.sent) == sorted(phones)
    match = (await _read(db, craig, night))["match"]
    assert match["movieId"] == str(film.id)
    bodies = set(
        await db.scalars(
            select(Notification.body).where(
                Notification.user_id.in_([craig.id, mark.id]),
                Notification.title.startswith("It's a match"),
            )
        )
    )
    assert bodies == {"Everyone who's in picked it. Tap to settle on it."}


async def test_adding_a_film_already_put_forward_is_agreeing_with_it(db: AsyncSession) -> None:
    """It used to be refused, "already on tonight's list", and left to be found and picked."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    film = await _film(db, "Both of us")
    first = await _add(db, craig, night, movieId=str(film.id))

    second = await _add(db, mark, night, movieId=str(film.id))

    cards = [card for card in second["items"] if card["movieId"] == str(film.id)]
    assert len(cards) == 1
    assert cards[0]["suggestionId"] == first["addedId"] == second["addedId"]
    assert (cards[0]["suggestedById"], cards[0]["myVote"]) == (str(craig.id), True)
    assert (await _read(db, mark, night))["match"]["movieId"] == str(film.id)


@pytest.mark.parametrize("first_by", ["tmdb", "page"])
async def test_one_film_is_one_card_however_it_is_named(db: AsyncSession, first_by: str) -> None:
    """A film put forward by its TMDB id may have a page here by the time it is added again."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    film = await _film(db, "Two names", owned=False, tmdb_id=990_000_101)
    by_page = {"movieId": str(film.id)}
    by_tmdb = {"tmdbId": film.tmdb_id, "title": film.title, "year": film.year}
    first, second = (by_tmdb, by_page) if first_by == "tmdb" else (by_page, by_tmdb)

    added = await _add(db, craig, night, **first)
    again = await _add(db, mark, night, **second)

    assert again["addedId"] == added["addedId"]
    ideas = [card for card in again["items"] if card["suggestedById"] is not None]
    assert len(ideas) == 1
    assert (await _read(db, mark, night))["match"]["title"] == film.title


async def test_a_film_nobody_owns_is_a_pick_too(db: AsyncSession) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)

    answer = await _add(db, craig, night, tmdbId=990_000_102, title="Rooftop Opera", year=2014)

    top = answer["items"][0]
    assert (top["title"], top["movieId"], top["myVote"]) == ("Rooftop Opera", None, True)


async def test_the_list_opens_on_peoples_ideas_newest_first_then_the_deal_in_its_order(
    db: AsyncSession,
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    genre = _genre()
    for number in range(DEAL_SIZE + 4):
        await _film(db, f"Shelf {number}", genre=genre)
    night = await _night(db, craig, mark, filters={"genre": genre})
    order = [
        str(movie.id)
        for movie, _ in await dealt_films(
            db, session=night, people=[craig.id, mark.id], limit=DEAL_SIZE
        )
    ]
    assert [card["movieId"] for card in await _list(db, craig, night)] == order

    ideas = [await _film(db, name) for name in ("First idea", "Second idea", "Third idea")]
    for who, film in zip((craig, mark, craig), ideas, strict=True):
        await _add(db, who, night, movieId=str(film.id))

    for who in (craig, mark):
        listed = [card["movieId"] for card in await _list(db, who, night)]
        assert listed[:3] == [str(film.id) for film in reversed(ideas)]
        assert listed[3:] == order


async def test_a_dealt_film_somebody_adds_becomes_their_idea_at_the_top(db: AsyncSession) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    genre = _genre()
    for number in range(4):
        await _film(db, f"Shelf {number}", genre=genre)
    night = await _night(db, craig, mark, filters={"genre": genre})
    before = await _list(db, craig, night)
    last = before[-1]

    after = await _add(db, craig, night, movieId=last["movieId"])

    assert [card["movieId"] for card in after["items"]] == [
        last["movieId"],
        *[card["movieId"] for card in before[:-1]],
    ]
    assert after["items"][0]["suggestedById"] == str(craig.id)


async def test_a_night_given_a_film_before_anyone_opens_it_is_still_dealt_its_ten(
    db: AsyncSession,
) -> None:
    """A film's own page can add to a night nobody has opened: the list used to be that film."""
    craig = await _person(db, "Craig")
    genre = _genre()
    for number in range(DEAL_SIZE + 2):
        await _film(db, f"Shelf {number}", genre=genre)
    night = await _night(db, craig, filters={"genre": genre})

    answer = await _add(db, craig, night, movieId=str((await _film(db, "The idea")).id))

    assert len(answer["items"]) == DEAL_SIZE + 1
    assert [card["suggestedById"] for card in answer["items"]].count(None) == DEAL_SIZE


async def test_an_idea_from_before_this_is_left_as_it_was(db: AsyncSession) -> None:
    """Ideas put forward before AL2 were not picks, and nobody's picks are written for them."""
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    old = await add_suggestion(
        db, session=night, user=craig, movie_id=(await _film(db, "An old idea")).id
    )

    card = next(
        item for item in await _list(db, craig, night) if item["suggestionId"] == str(old.id)
    )
    assert (card["suggestedById"], card["myVote"]) == (str(craig.id), None)


async def test_adding_a_film_keeps_a_night_from_closing_itself(db: AsyncSession) -> None:
    """A night nobody has picked on closes after two days; an added film is a pick."""
    craig = await _person(db, "Craig")
    night = await _night(db, craig, created=utcnow() - timedelta(days=1))
    await _add(db, craig, night, movieId=str((await _film(db, "An idea")).id))
    night.created_at = utcnow() - timedelta(days=10)
    await db.flush()

    async with _as(db, craig) as client:
        assert (await client.get("/api/v1/movie-night")).status_code == 200
    assert (await _reload(db, night)).status == "open"


async def test_a_film_cannot_be_added_to_a_night_that_has_ended(db: AsyncSession) -> None:
    craig = await _person(db, "Craig")
    night = await _night(db, craig)
    film = await _film(db, "Too late")
    night.status = "ended"
    await db.flush()

    async with _as(db, craig) as client:
        answer = await client.post(
            f"/api/v1/movie-night/{night.id}/suggestions", json={"movieId": str(film.id)}
        )
    assert answer.status_code == 409
    assert (
        await db.scalar(
            select(MovieNightSuggestion.id).where(MovieNightSuggestion.session_id == night.id)
        )
        is None
    )


@pytest.mark.parametrize("by", ["picking", "adding"])
async def test_a_push_that_fails_outright_never_fails_the_match(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch, by: str
) -> None:
    """The pick and the match are committed before the push goes out. Whatever goes wrong
    sending it, the person who completed the match is still told."""

    async def broken(*_: object, **__: object) -> None:
        raise RuntimeError("the push service fell over")

    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    film = await _film(db, "Agreed")
    await ensure_seeded(db, session=night)
    pick = await add_suggestion(db, session=night, user=craig, movie_id=film.id)
    await record_vote(db, session=night, user=craig, suggestion=pick, liked=True)
    await db.commit()
    monkeypatch.setattr(night_sessions, "deliver_pending", broken)

    async with _as(db, mark) as client:
        if by == "picking":
            answer = await client.post(
                f"/api/v1/movie-night/{night.id}/votes",
                json={"suggestionId": str(pick.id), "liked": True},
            )
        else:
            answer = await client.post(
                f"/api/v1/movie-night/{night.id}/suggestions", json={"movieId": str(film.id)}
            )
        assert answer.status_code < 300, answer.text
        match = (await client.get(f"/api/v1/movie-night/{night.id}")).json()["match"]
    assert match["movieId"] == str(film.id)
    queued = list(
        await db.scalars(
            select(Notification.status).where(
                Notification.user_id.in_([craig.id, mark.id]),
                Notification.title.startswith("It's a match"),
            )
        )
    )
    assert queued == ["queued", "queued"], "kept for the next pass to send"
