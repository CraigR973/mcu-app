"""The one movie list (AT2, #474): any film, upvotes by name, spent once it is in your diary."""

from __future__ import annotations

import uuid
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie_list import MovieListFilm, MovieListVote
from src.models.movie_night import MovieNightParticipant, MovieNightSuggestion
from src.models.profile import Profile
from src.models.watch_log import WatchLog
from src.services.movie_list import add_film, standing_votes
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

    first = await _call(db, craig, "POST", "movie-list", {"movieId": str(heat.id)})
    # Mark names it by its TMDB id: it is the same film.
    second = await _call(
        db, mark, "POST", "movie-list", {"tmdbId": heat.tmdb_id, "title": "Heat, again"}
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
    added = await _call(
        db, craig, "POST", "movie-list", {"tmdbId": tmdb_id, "title": "Nobody owns it"}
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
    # Watched before the upvote, and logged before it: wanting it again stands.
    await _diary(db, craig, heat.id, date(2020, 1, 1))
    film, _ = await add_film(db, user=craig, movie_id=heat.id, now=utcnow() - timedelta(hours=1))
    await add_film(db, user=mark, movie_id=heat.id, now=utcnow() - timedelta(hours=1))

    async def voters() -> set[uuid.UUID]:
        return {voter for _, voter, _, _ in await standing_votes(db, [film.id])}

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
    await add_film(db, user=craig, movie_id=heat.id)
    assert await voters() == {craig.id, mark.id}, "and it can be wanted again"


async def test_a_night_ranks_the_list_by_who_is_coming(db: AsyncSession) -> None:
    craig, mark, sam, alex = [await _person(db, n) for n in ("Craig", "Mark", "Sam", "Alex")]
    popular, ours = await _film(db, "Popular"), await _film(db, "Ours")
    ids = []
    for who, film in ((sam, popular), (alex, popular), (craig, ours), (mark, ours)):
        ids.append(str((await add_film(db, user=who, movie_id=film.id))[0].id))
    await add_film(db, user=sam, movie_id=ours.id)
    await add_film(db, user=sam, movie_id=popular.id)
    night = await _night(db, craig, mark)

    listed = await _call(db, craig, "GET", f"movie-list?nightId={night.id}")

    cards = _mine(listed, *ids)
    assert [card["title"] for card in cards] == [ours.title, popular.title]
    assert [card["goingUpvotes"] for card in cards] == [2, 0]
    async with _as(db, sam) as client:
        assert (await client.get(f"/api/v1/movie-list?nightId={night.id}")).status_code == 404


async def test_anybody_coming_chooses_any_film_from_the_list(db: AsyncSession) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    film, _ = await add_film(db, user=craig, tmdb_id=unique_id(), title="Rented", year=1999)
    night = await _night(db, craig, mark)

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
    await add_film(db, user=craig, movie_id=listed.id)
    ideas = await _call(db, craig, "GET", "movie-list/ideas")
    assert str(listed.id) not in [idea["movieId"] for idea in ideas["items"]]
    assert len(ideas["items"]) <= DEAL_SIZE


async def test_the_list_starts_with_what_people_put_forward_and_only_their_upvote(
    db: AsyncSession,
) -> None:
    """Migration 095's backfill, run over a past night."""
    from importlib import util
    from pathlib import Path

    path = Path(__file__).parents[1] / "migrations" / "versions" / "095_movie_list.py"
    spec = util.spec_from_file_location("m095", path)
    assert spec is not None and spec.loader is not None
    migration = util.module_from_spec(spec)
    spec.loader.exec_module(migration)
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

    from sqlalchemy import text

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
