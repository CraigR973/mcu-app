"""AV2 (#479): what a copied night brings, taking a copied film off, and the nights from before
nights had lists of their own."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie import Movie
from src.models.movie_night import MovieNightSession, MovieNightSuggestion
from src.models.profile import Profile
from src.services.movie_list import OnList, add_film
from tests.test_movie_list import _call, _diary
from tests.test_movie_night_ae10 import _film, _night
from tests.test_movie_night_send import _as, _person
from tests.test_movie_night_send import _clear_overrides as _clear_overrides
from tests.test_movie_night_send import db as db
from tests.unique_ids import unique_id


async def _titles(db: AsyncSession, who: Profile, night_id: object) -> set[str]:
    listed = await _call(db, who, "GET", f"movie-list?nightId={night_id}")
    return {film["title"] for film in listed["items"]}


async def _offered(db: AsyncSession, who: Profile, night: MovieNightSession) -> list[str]:
    films = (await _call(db, who, "GET", f"movie-night/{night.id}/copy"))["items"]
    return [film["title"] for film in films]


def _put(
    night: MovieNightSession, who: Profile | None, film: Movie | None = None, **named: object
) -> MovieNightSuggestion:
    """A film on a night as it was kept before nights had lists: a suggestion, and its person."""
    if film is not None:
        named = {"movie_id": film.id, "title": film.title}
    created = night.created_at if isinstance(night.created_at, datetime) else utcnow()
    return MovieNightSuggestion(
        id=uuid.uuid4(),
        session_id=night.id,
        suggested_by=who.id if who else None,
        created_at_utc=created,
        **named,
    )


async def test_a_copy_leaves_out_the_film_the_night_settled_on(db: AsyncSession) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    old = await _night(db, craig, mark)
    on = OnList(night_id=old.id)
    heat, alien = await _film(db, "Heat"), await _film(db, "Alien")
    chosen, _ = await add_film(db, user=craig, on=on, movie_id=heat.id)
    await add_film(db, user=mark, on=on, movie_id=alien.id)
    rented, _ = await add_film(db, user=mark, on=on, tmdb_id=unique_id(), title="Rented")
    # Nobody logs it: the night's own choice is enough.
    await _call(db, mark, "POST", f"movie-night/{old.id}/settle", {"filmId": str(chosen.id)})
    await _call(db, craig, "POST", f"movie-night/{old.id}/end", {})

    assert await _offered(db, craig, old) == [alien.title, "Rented"]
    copied = await _call(db, craig, "POST", f"movie-night/{old.id}/copy", {})
    assert await _titles(db, craig, copied["id"]) == {alien.title, "Rented"}
    # The past night still lists it, and naming it does not bring it.
    assert heat.title in await _titles(db, craig, old.id)
    body = {"films": [str(chosen.id), str(rented.id)]}
    named = await _call(db, craig, "POST", f"movie-night/{old.id}/copy", body)
    assert await _titles(db, craig, named["id"]) == {"Rented"}


async def test_a_film_nobody_owns_is_left_out_by_its_tmdb_id(db: AsyncSession) -> None:
    craig = await _person(db, "Craig")
    old = await _night(db, craig)
    film, _ = await add_film(
        db, user=craig, on=OnList(night_id=old.id), tmdb_id=unique_id(), title="Rented"
    )
    await _call(db, craig, "POST", f"movie-night/{old.id}/settle", {"filmId": str(film.id)})
    await _call(db, craig, "POST", f"movie-night/{old.id}/end", {})

    assert await _offered(db, craig, old) == []


async def test_a_night_called_off_brings_its_film_too(db: AsyncSession) -> None:
    craig = await _person(db, "Craig")
    old = await _night(db, craig, planned=utcnow() + timedelta(days=2))
    heat = await _film(db, "Heat")
    film, _ = await add_film(db, user=craig, on=OnList(night_id=old.id), movie_id=heat.id)
    await _call(db, craig, "POST", f"movie-night/{old.id}/settle", {"filmId": str(film.id)})
    await _call(db, craig, "POST", f"movie-night/{old.id}/end", {})

    assert await _offered(db, craig, old) == [heat.title], "it was never watched"


async def test_anybody_takes_off_a_copied_film_that_nobody_wants(db: AsyncSession) -> None:
    craig, mark, sam = [await _person(db, n) for n in ("Craig", "Mark", "Sam")]
    old = await _night(db, craig, mark)
    for title in ("Heat", "Alien"):
        film = await _film(db, title)
        await add_film(db, user=craig, on=OnList(night_id=old.id), movie_id=film.id)
    copied = await _call(db, craig, "POST", f"movie-night/{old.id}/copy", {})
    path = f"movie-list?nightId={copied['id']}"
    wanted, unwanted = (await _call(db, craig, "GET", path))["items"]
    await _call(db, craig, "PUT", f"movie-list/{wanted['id']}/upvote", {"on": True})

    left = await _call(db, mark, "DELETE", f"movie-list/{unwanted['id']}")

    assert [film["id"] for film in left["items"]] == [wanted["id"]]
    added = await _call(
        db,
        mark,
        "POST",
        "movie-list",
        {"nightId": copied["id"], "tmdbId": unique_id(), "title": "Rented"},
    )
    for who, film_id, code, words in (
        # Somebody wants it now, so it is not Mark's to take off.
        (mark, wanted["id"], 422, "upvoted"),
        # Added here, not brought: it goes with its last upvote, as before.
        (mark, added["addedId"], 422, "upvote back"),
        # Not on the night at all.
        (sam, wanted["id"], 404, "not found"),
    ):
        async with _as(db, who) as client:
            refused = await client.delete(f"/api/v1/movie-list/{film_id}")
        assert (refused.status_code, words in refused.json()["detail"]) == (code, True)

    # Nor once the night has ended.
    await _call(db, craig, "PUT", f"movie-list/{wanted['id']}/upvote", {"on": False})
    await _call(db, craig, "POST", f"movie-night/{copied['id']}/end", {})
    async with _as(db, craig) as client:
        assert (await client.delete(f"/api/v1/movie-list/{wanted['id']}")).status_code == 409


async def test_a_night_from_before_lists_shows_what_people_put_forward_and_copies(
    db: AsyncSession,
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    then = utcnow() - timedelta(days=60)
    old = await _night(db, craig, mark, created=then)
    old.status, old.ended_at_utc = "ended", then + timedelta(hours=9)
    heat = await _film(db, "Heat", tmdb_id=unique_id())
    dealt, seen = await _film(db, "Dealt"), await _film(db, "Seen")
    owned_since = await _film(db, "Owned since", tmdb_id=unique_id())
    db.add_all(
        [
            _put(old, craig, heat),
            # The same film, from outside the collection.
            _put(old, mark, tmdb_id=heat.tmdb_id, title="Heat (1995)"),
            _put(old, mark, seen),
            _put(old, mark, tmdb_id=unique_id(), title="Rented"),
            _put(old, craig, tmdb_id=owned_since.tmdb_id, title="Its old name"),
            # The night dealt ten of its own, which nobody put forward.
            _put(old, None, dealt),
        ]
    )
    await db.flush()
    await _diary(db, mark, seen.id, utcnow().date())

    listed = (await _call(db, craig, "GET", f"movie-list?nightId={old.id}"))["items"]

    assert {film["title"] for film in listed} == {
        heat.title,
        seen.title,
        "Rented",
        owned_since.title,
    }
    (card,) = [film for film in listed if film["title"] == heat.title]
    assert [who["displayName"] for who in card["upvotes"]] == [
        craig.display_name,
        mark.display_name,
    ]

    # Mark has seen one since, so that does not come; nobody's upvote does.
    offered = await _offered(db, craig, old)
    assert offered == sorted([heat.title, "Rented", owned_since.title], key=str.casefold)
    copied = await _call(db, craig, "POST", f"movie-night/{old.id}/copy", {})
    brought = (await _call(db, craig, "GET", f"movie-list?nightId={copied['id']}"))["items"]
    assert sorted(film["title"] for film in brought) == sorted(offered)
    assert all(film["upvotes"] == [] for film in brought)


async def test_an_old_night_leaves_out_the_film_everybody_agreed_on(db: AsyncSession) -> None:
    craig = await _person(db, "Craig")
    old = await _night(db, craig, created=utcnow() - timedelta(days=60))
    old.status, old.ended_at_utc = "ended", utcnow() - timedelta(days=59)
    cards = [_put(old, craig, await _film(db, title)) for title in ("Heat", "Alien")]
    db.add_all(cards)
    await db.flush()
    old.matched_suggestion_id = cards[0].id
    await db.flush()

    assert await _offered(db, craig, old) == [cards[1].title]


async def test_a_night_with_its_own_list_never_reads_its_old_cards(db: AsyncSession) -> None:
    craig = await _person(db, "Craig")
    old = await _night(db, craig)
    heat, alien = await _film(db, "Heat"), await _film(db, "Alien")
    await add_film(db, user=craig, on=OnList(night_id=old.id), movie_id=heat.id)
    db.add(_put(old, craig, alien))
    await _call(db, craig, "POST", f"movie-night/{old.id}/end", {})

    assert await _titles(db, craig, old.id) == {heat.title}
    assert await _offered(db, craig, old) == [heat.title]
