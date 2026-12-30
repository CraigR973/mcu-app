"""A night's list and a watchlist's (AT2, #474; AU2, #475): any film, upvotes by name, spent
once it is in your diary."""

from __future__ import annotations

import uuid
from datetime import date, timedelta
from importlib import util
from pathlib import Path
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie_list import MovieListFilm, MovieListVote, Watchlist, WatchlistMember
from src.models.movie_night import MovieNightParticipant, MovieNightSuggestion
from src.models.profile import Profile
from src.models.watch_log import WatchLog
from src.services.movie_list import OnList, add_film, standing_votes
from src.services.movie_night.deal import DEAL_SIZE, REWATCH_SLOTS, dealt_films
from tests.test_movie_night_ae10 import _film, _night, _watch
from tests.test_movie_night_send import _as, _person
from tests.test_movie_night_send import _clear_overrides as _clear_overrides
from tests.test_movie_night_send import db as db
from tests.unique_ids import unique_id


async def _call(
    db: AsyncSession, who: Profile, method: str, path: str, body: dict | None = None
) -> dict:
    async with _as(db, who) as client:
        answer = await client.request(method, f"/api/v1/{path}", json=body)
    assert answer.status_code in (200, 201), answer.text
    return dict(answer.json())


def _mine(listed: dict, *ids: str) -> list[dict]:
    """The cards with these ids, in the order the list shows them."""
    return [film for film in listed["items"] if film["id"] in ids]


async def _diary(db: AsyncSession, who: Profile, film_id: uuid.UUID, day: date) -> WatchLog:
    viewing = WatchLog(id=uuid.uuid4(), movie_id=film_id, user_id=who.id, watched_at=day)
    db.add(viewing)
    await db.flush()
    return viewing


async def test_adding_a_film_that_is_already_there_upvotes_it(db: AsyncSession) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    heat = await _film(db, "Heat", tmdb_id=unique_id())
    night = str((await _night(db, craig, mark)).id)

    first = await _call(
        db, craig, "POST", "movie-list", {"nightId": night, "movieId": str(heat.id)}
    )
    # Mark names it by its TMDB id: it is the same film.
    second = await _call(
        db,
        mark,
        "POST",
        "movie-list",
        {"nightId": night, "tmdbId": heat.tmdb_id, "title": "Heat, again"},
    )

    assert (first["alreadyThere"], second["alreadyThere"]) == (False, True)
    assert first["addedId"] == second["addedId"]
    (card,) = _mine(second, first["addedId"])
    assert card["title"] == heat.title and card["owned"] is True and card["mine"] is True
    assert [vote["displayName"] for vote in card["upvotes"]] == [
        mark.display_name,
        craig.display_name,
    ], "the reader first"


async def test_one_upvote_each_and_the_last_one_taken_back_takes_the_film_off(
    db: AsyncSession,
) -> None:
    craig = await _person(db, "Craig")
    tmdb_id = unique_id()
    night = str((await _night(db, craig)).id)
    added = await _call(
        db,
        craig,
        "POST",
        "movie-list",
        {"nightId": night, "tmdbId": tmdb_id, "title": "Nobody owns it"},
    )
    path = f"movie-list/{added['addedId']}/upvote"

    again = await _call(db, craig, "PUT", path, {"on": True})
    assert len(_mine(again, added["addedId"])[0]["upvotes"]) == 1
    gone = await _call(db, craig, "PUT", path, {"on": False})
    assert _mine(gone, added["addedId"]) == []
    back = await _call(db, craig, "PUT", path, {"on": True})
    assert _mine(back, added["addedId"])[0]["mine"] is True


async def test_an_upvote_is_spent_once_the_film_is_in_your_diary(db: AsyncSession) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    heat = await _film(db, "Heat")
    on = OnList(night_id=(await _night(db, craig, mark)).id)
    # Watched before the upvote, and logged before it: wanting it again stands.
    await _diary(db, craig, heat.id, date(2020, 1, 1))
    film, _ = await add_film(
        db, user=craig, on=on, movie_id=heat.id, now=utcnow() - timedelta(hours=1)
    )
    await add_film(db, user=mark, on=on, movie_id=heat.id, now=utcnow() - timedelta(hours=1))

    async def voters() -> set[uuid.UUID]:
        return {voter for _, voter, _, _ in await standing_votes(db, on, film_ids=[film.id])}

    assert await voters() == {craig.id, mark.id}
    # An old viewing synced afterwards is not a new one.
    await _diary(db, craig, heat.id, date(2021, 1, 1))
    assert await voters() == {craig.id, mark.id}

    tonight = await _diary(db, craig, heat.id, utcnow().date() + timedelta(days=1))
    assert await voters() == {mark.id}, "only the one who watched it"
    tonight.deleted_at = utcnow()
    await db.flush()
    assert await voters() == {craig.id, mark.id}, "undoing the entry brings it back"

    tonight.deleted_at = None
    await db.flush()
    await add_film(db, user=craig, on=on, movie_id=heat.id)
    assert await voters() == {craig.id, mark.id}, "and it can be wanted again"


async def test_a_night_ranks_the_list_by_who_is_coming(db: AsyncSession) -> None:
    craig, mark, sam, alex = [await _person(db, n) for n in ("Craig", "Mark", "Sam", "Alex")]
    popular, ours = await _film(db, "Popular"), await _film(db, "Ours")
    night = await _night(db, craig, mark)
    on = OnList(night_id=night.id)
    ids = []
    for who, film in ((sam, popular), (alex, popular), (craig, ours), (mark, ours)):
        ids.append(str((await add_film(db, user=who, on=on, movie_id=film.id))[0].id))
    await add_film(db, user=sam, on=on, movie_id=ours.id)
    await add_film(db, user=sam, on=on, movie_id=popular.id)

    listed = await _call(db, craig, "GET", f"movie-list?nightId={night.id}")

    cards = _mine(listed, *ids)
    assert [card["title"] for card in cards] == [ours.title, popular.title]
    assert [card["goingUpvotes"] for card in cards] == [2, 0]
    async with _as(db, sam) as client:
        assert (await client.get(f"/api/v1/movie-list?nightId={night.id}")).status_code == 404


async def test_anybody_coming_chooses_any_film_from_the_list(db: AsyncSession) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    night = await _night(db, craig, mark)
    on = OnList(night_id=night.id)
    film, _ = await add_film(db, user=craig, on=on, tmdb_id=unique_id(), title="Rented", year=1999)

    chosen = await _call(
        db, mark, "POST", f"movie-night/{night.id}/settle", {"filmId": str(film.id)}
    )

    assert chosen["settled"]["film"]["title"] == "Rented"
    card = await db.scalar(
        select(MovieNightSuggestion).where(MovieNightSuggestion.session_id == night.id)
    )
    assert card is not None and card.tmdb_id == film.tmdb_id and card.suggested_by == craig.id
    again = await _call(db, mark, "POST", f"movie-night/{night.id}/settle", {"filmId": None})
    assert again["settled"] is None
    # It stays on the list, and choosing it again makes no second card.
    await _call(db, craig, "POST", f"movie-night/{night.id}/settle", {"filmId": str(film.id)})
    cards = await db.scalars(
        select(MovieNightSuggestion.id).where(MovieNightSuggestion.session_id == night.id)
    )
    assert len(list(cards)) == 1
    assert await db.scalar(
        select(MovieNightParticipant.id)
        .where(MovieNightParticipant.session_id == night.id)
        .limit(1)
    )


async def test_the_ideas_are_ten_with_up_to_four_worth_a_rewatch_and_none_on_the_list(
    db: AsyncSession,
) -> None:
    craig = await _person(db, "Craig")
    loved = [await _film(db, f"Loved {n}") for n in range(6)]
    for film in loved:
        await _watch(db, craig, film, rating="4.5")
    for n in range(8):
        await _film(db, f"Unseen {n}")

    dealt = await dealt_films(db, seed="a", people=[craig.id])

    assert len(dealt) == DEAL_SIZE
    assert [why for _, why in dealt].count("worthARewatch") == REWATCH_SLOTS
    listed = dealt[0][0]
    night = await _night(db, craig)
    await add_film(db, user=craig, on=OnList(night_id=night.id), movie_id=listed.id)
    ideas = await _call(db, craig, "GET", f"movie-list/ideas?nightId={night.id}")
    assert str(listed.id) not in [idea["movieId"] for idea in ideas["items"]]
    assert len(ideas["items"]) <= DEAL_SIZE


async def test_the_old_picks_start_a_list_and_the_shared_list_becomes_a_watchlist(
    db: AsyncSession,
) -> None:
    """Migration 095's backfill, run over a past night, then 096 moving it to a watchlist."""
    migration = _migration("095_movie_list")
    statements: list[str] = []

    class Op:
        def __getattr__(self, name: str):
            return lambda *args, **kwargs: statements.append(args[0]) if name == "execute" else None

    migration.op = Op()
    migration.upgrade()
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    heat, dealt = await _film(db, "Heat", tmdb_id=unique_id()), await _film(db, "Dealt")
    for who, film, night in (
        (craig, heat, await _night(db, craig)),
        (mark, heat, await _night(db, mark)),
        (None, dealt, await _night(db, craig)),
    ):
        db.add(
            MovieNightSuggestion(
                id=uuid.uuid4(),
                session_id=night.id,
                suggested_by=who.id if who else None,
                movie_id=film.id,
                title=film.title,
            )
        )
    await db.flush()

    # As the table stood before 096; rolled back with the test.
    await db.execute(text("ALTER TABLE movie_list_films DROP CONSTRAINT ck_movie_list_films_list"))
    for statement in statements[:2]:
        await db.execute(text(statement))

    cards = list(
        await db.scalars(
            select(MovieListFilm).where(MovieListFilm.movie_id.in_([heat.id, dealt.id]))
        )
    )
    assert [card.movie_id for card in cards] == [heat.id], "once, and nothing the night dealt"
    voters = await db.scalars(
        select(MovieListVote.user_id).where(MovieListVote.film_id == cards[0].id)
    )
    assert set(voters) == {craig.id, mark.id}

    move = _migration("096_lists_per_night_and_watchlists").MOVE_THE_LIST
    await db.execute(text(move))

    watchlist_id = await db.scalar(
        select(MovieListFilm.watchlist_id).where(MovieListFilm.id == cards[0].id)
    )
    watchlist = await db.get_one(Watchlist, watchlist_id)
    assert watchlist.name == "Movie night ideas" and watchlist.created_by is not None
    members = await db.scalars(
        select(WatchlistMember.user_id).where(WatchlistMember.watchlist_id == watchlist_id)
    )
    assert {craig.id, mark.id} <= set(members)


def _migration(name: str):
    path = Path(__file__).parents[1] / "migrations" / "versions" / f"{name}.py"
    spec = util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    migration = util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    return migration


async def test_a_watchlist_is_seen_only_by_those_on_it_and_its_maker_chooses_them(
    db: AsyncSession,
) -> None:
    craig, mark, sam = [await _person(db, n) for n in ("Craig", "Mark", "Sam")]
    made = await _call(
        db, craig, "POST", "watchlists", {"name": " Horror ", "userIds": [str(mark.id)]}
    )
    assert made["name"] == "Horror" and made["canManage"] is True
    path, on = f"watchlists/{made['id']}", f"watchlistId={made['id']}"
    body = {"watchlistId": made["id"], "tmdbId": unique_id(), "title": "Nobody owns it"}

    added = await _call(db, mark, "POST", "movie-list", body)
    async with _as(db, sam) as client:
        assert (await client.get(f"/api/v1/{path}")).status_code == 404
        assert (await client.get(f"/api/v1/movie-list?{on}")).status_code == 404
        assert (await client.post("/api/v1/movie-list", json=body)).status_code == 404
        gone = await client.delete(f"/api/v1/movie-list/{added['addedId']}")
        assert gone.status_code == 404
    async with _as(db, mark) as client:
        refused = await client.patch(f"/api/v1/{path}", json={"name": "Mine now"})
        assert refused.status_code == 403
        assert (await client.delete(f"/api/v1/{path}")).status_code == 403
    async with _as(db, craig) as client:
        alone = await client.post(
            "/api/v1/watchlists", json={"name": "Just me", "userIds": [str(craig.id)]}
        )
        assert alone.status_code == 422

    # Anybody on it takes a film off, whoever wants it.
    emptied = await _call(db, craig, "DELETE", f"movie-list/{added['addedId']}")
    assert emptied["items"] == []

    changed = await _call(db, craig, "PATCH", path, {"userIds": [str(sam.id)]})
    assert {p["id"] for p in changed["people"]} == {str(craig.id), str(sam.id)}
    async with _as(db, craig) as client:
        assert (await client.delete(f"/api/v1/{path}")).status_code == 204
        assert (await client.get(f"/api/v1/{path}")).status_code == 404


async def test_each_night_has_its_own_list_and_a_past_one_copies_to_a_new_date(
    db: AsyncSession,
) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    old = await _night(db, craig, mark)
    heat = await _film(db, "Heat")
    film, _ = await add_film(
        db,
        user=craig,
        on=OnList(night_id=old.id),
        movie_id=heat.id,
        now=utcnow() - timedelta(days=2),
    )
    await add_film(
        db,
        user=mark,
        on=OnList(night_id=old.id),
        movie_id=heat.id,
        now=utcnow() - timedelta(days=2),
    )
    other = await _night(db, craig, mark)
    assert (await _call(db, craig, "GET", f"movie-list?nightId={other.id}"))["items"] == []

    # It ends, and Craig then watches the film: the night still reads as it stood.
    old.status, old.ended_at_utc = "ended", utcnow() - timedelta(days=1)
    await _diary(db, craig, heat.id, utcnow().date())
    (card,) = (await _call(db, craig, "GET", f"movie-list?nightId={old.id}"))["items"]
    assert len(card["upvotes"]) == 2
    async with _as(db, craig) as client:
        refused = await client.post(
            "/api/v1/movie-list", json={"nightId": str(old.id), "movieId": str(heat.id)}
        )
        assert refused.status_code == 409
        voted = await client.put(f"/api/v1/movie-list/{film.id}/upvote", json={"on": False})
        assert voted.status_code == 409

    copied = await _call(db, craig, "POST", f"movie-night/{old.id}/copy", {})

    assert copied["status"] == "open" and copied["participantCount"] == 2
    (again,) = (await _call(db, craig, "GET", f"movie-list?nightId={copied['id']}"))["items"]
    assert again["upvotes"] == [], "upvotes start again"

    # With nobody's upvote it stays, is upvoted and taken back, and comes with the next copy too.
    path = f"movie-list/{again['id']}/upvote"
    voted = await _call(db, mark, "PUT", path, {"on": True})
    assert [p["id"] for p in voted["items"][0]["upvotes"]] == [str(mark.id)]
    back = await _call(db, mark, "PUT", path, {"on": False})
    assert [film["upvotes"] for film in back["items"]] == [[]]
    next_one = await _call(db, craig, "POST", f"movie-night/{copied['id']}/copy", {})
    assert (await _call(db, craig, "GET", f"movie-list?nightId={next_one['id']}"))["total"] == 1


async def test_a_copy_brings_only_the_films_chosen(db: AsyncSession) -> None:
    craig = await _person(db, "Craig")
    old = await _night(db, craig)
    for title in ("Ronin", "Heat", "Alien"):
        film = await _film(db, title)
        await add_film(db, user=craig, on=OnList(night_id=old.id), movie_id=film.id)
    old.status, old.ended_at_utc = "ended", utcnow()
    await db.commit()

    offered = (await _call(db, craig, "GET", f"movie-night/{old.id}/copy"))["items"]
    assert [film["title"].split()[0] for film in offered] == ["Alien", "Heat", "Ronin"]

    async def brought(body: dict[str, Any]) -> list[str]:
        made = await _call(db, craig, "POST", f"movie-night/{old.id}/copy", body)
        listed = await _call(db, craig, "GET", f"movie-list?nightId={made['id']}")
        return sorted(film["title"].split()[0] for film in listed["items"])

    assert await brought({"films": [offered[1]["id"]]}) == ["Heat"]
    assert await brought({"films": []}) == []
    assert await brought({}) == ["Alien", "Heat", "Ronin"]


async def test_a_film_watched_since_does_not_come_with_a_copy(db: AsyncSession) -> None:
    craig = await _person(db, "Craig")
    old = await _night(db, craig)
    heat = await _film(db, "Heat")
    await add_film(
        db,
        user=craig,
        on=OnList(night_id=old.id),
        movie_id=heat.id,
        now=utcnow() - timedelta(days=2),
    )
    old.status, old.ended_at_utc = "ended", utcnow() - timedelta(days=1)
    await _diary(db, craig, heat.id, utcnow().date())

    copied = await _call(db, craig, "POST", f"movie-night/{old.id}/copy", {})

    assert (await _call(db, craig, "GET", f"movie-list?nightId={copied['id']}"))["items"] == []
