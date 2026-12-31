"""AV2 (#479): leaving a watchlist, who looks after it then, and the line on Home when somebody is
put on one."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie_list import Watchlist, WatchlistMember
from src.models.notification import Notification
from src.models.profile import Profile
from src.services.erase import erase, plan_erase
from src.services.watchlists import added_key, hand_over_all
from tests.test_movie_list import _call
from tests.test_movie_night_send import _as, _person, _phone
from tests.test_movie_night_send import _clear_overrides as _clear_overrides
from tests.test_movie_night_send import db as db
from tests.test_movie_night_send import pushes as pushes
from tests.unique_ids import unique_id


async def _make(db: AsyncSession, maker: Profile, *others: Profile) -> dict[str, Any]:
    body = {"name": "Friday horrors", "userIds": [str(who.id) for who in others]}
    return await _call(db, maker, "POST", "watchlists", body)


async def _leave(db: AsyncSession, who: Profile, watchlist_id: str) -> int:
    async with _as(db, who) as client:
        return (await client.post(f"/api/v1/watchlists/{watchlist_id}/leave")).status_code


async def _on_home(db: AsyncSession, who: Profile) -> list[dict[str, Any]]:
    return list((await _call(db, who, "GET", "needs-you"))["watchlistsAdded"])


async def _joined(db: AsyncSession, made: dict[str, Any], who: Profile, days_ago: int) -> None:
    await db.execute(
        update(Notification)
        .where(Notification.dedupe_key.like(f"watchlist-added:{made['id']}:{who.id}"))
        .values(created_at_utc=utcnow() - timedelta(days=days_ago))
    )


async def test_being_added_is_a_line_on_home_until_it_is_opened_and_never_a_push(
    db: AsyncSession, pushes: Any
) -> None:
    craig, mark, sam = [await _person(db, n) for n in ("Craig", "Mark", "Sam")]
    await _phone(db, mark)
    made = await _make(db, craig, mark, sam)
    body = {"watchlistId": made["id"], "tmdbId": unique_id(), "title": "Rented"}
    await _call(db, craig, "POST", "movie-list", body)

    assert await _on_home(db, craig) == [], "whoever made it knows"
    (line,) = await _on_home(db, mark)
    assert line == {
        "watchlistId": made["id"],
        "name": "Friday horrors",
        "withNames": sorted([craig.display_name, sam.display_name]),
        "films": 1,
    }
    # Reading Home, or the tab, does not clear it; opening the watchlist does, for them alone.
    await _call(db, mark, "GET", "watchlists")
    assert len(await _on_home(db, mark)) == 1
    await _call(db, mark, "GET", f"watchlists/{made['id']}")
    assert await _on_home(db, mark) == [] and len(await _on_home(db, sam)) == 1
    assert pushes.sent == []
    row = await db.scalar(select(Notification).where(Notification.user_id == mark.id))
    assert row is not None and (row.status, row.delivered_count) == ("suppressed", 0)


async def test_changing_who_is_on_it_tells_only_whoever_is_new(db: AsyncSession) -> None:
    craig, mark, sam = [await _person(db, n) for n in ("Craig", "Mark", "Sam")]
    made = await _make(db, craig, mark)
    path = f"watchlists/{made['id']}"
    await _call(db, mark, "GET", path)

    both = {"userIds": [str(mark.id), str(sam.id)]}
    await _call(db, craig, "PATCH", path, both)
    assert await _on_home(db, mark) == [] and len(await _on_home(db, sam)) == 1

    # Taken off, the line goes; put back, it is news again.
    await _call(db, craig, "PATCH", path, {"userIds": [str(mark.id)]})
    assert await _on_home(db, sam) == []
    await _call(db, craig, "PATCH", path, both)
    assert len(await _on_home(db, sam)) == 1
    async with _as(db, craig) as client:
        assert (await client.delete(f"/api/v1/{path}")).status_code == 204
    assert await _on_home(db, sam) == [], "a deleted one is nobody's"


async def test_anybody_leaves_and_what_they_added_stays(db: AsyncSession) -> None:
    craig, mark, sam = [await _person(db, n) for n in ("Craig", "Mark", "Sam")]
    made = await _make(db, craig, mark)
    path = f"watchlists/{made['id']}"
    body = {"watchlistId": made["id"], "tmdbId": unique_id(), "title": "Rented"}
    await _call(db, mark, "POST", "movie-list", body)

    assert await _leave(db, sam, made["id"]) == 404
    assert await _leave(db, mark, made["id"]) == 204

    assert await _leave(db, mark, made["id"]) == 404, "already off it"
    async with _as(db, mark) as client:
        assert (await client.get(f"/api/v1/{path}")).status_code == 404
    still = await _call(db, craig, "GET", path)
    assert ([who["id"] for who in still["people"]], still["films"]) == ([str(craig.id)], 1)
    assert still["canManage"] is True


async def test_when_its_maker_leaves_whoever_has_been_on_it_longest_takes_over(
    db: AsyncSession,
) -> None:
    craig, mark, sam, alex = [await _person(db, n) for n in ("Craig", "Mark", "Sam", "Alex")]
    made = await _make(db, craig, mark, sam, alex)
    path = f"watchlists/{made['id']}"
    for who, days in ((mark, 2), (sam, 9), (alex, 30)):
        await _joined(db, made, who, days)
    # Alex has been on it longest, but is paused.
    alex.is_active = False
    await db.flush()

    assert await _leave(db, craig, made["id"]) == 204
    assert (await _call(db, sam, "GET", path))["canManage"] is True
    assert (await _call(db, mark, "GET", path))["canManage"] is False
    await _call(db, sam, "PATCH", path, {"name": "Sunday horrors"})

    # The last one out deletes it.
    for who in (sam, mark):
        assert await _leave(db, who, made["id"]) == 204
    alex.is_active = True
    await db.flush()
    assert (await _call(db, alex, "GET", path))["canManage"] is True
    assert await _leave(db, alex, made["id"]) == 204
    gone = await db.get_one(Watchlist, made["id"], populate_existing=True)
    assert gone.deleted_at is not None and gone.created_by is None


async def test_somebody_with_no_line_was_there_from_the_start(db: AsyncSession) -> None:
    """The one watchlist from before lines were kept: whoever has none comes first."""
    craig, mark, sam = [await _person(db, n) for n in ("Craig", "Mark", "Sam")]
    made = await _make(db, craig, mark, sam)
    await _joined(db, made, mark, 300)
    line = await db.scalar(
        select(Notification).where(Notification.dedupe_key.like(f"%{made['id']}:{sam.id}"))
    )
    assert line is not None and line.dedupe_key == added_key(
        (await db.get_one(Watchlist, made["id"])).id, sam.id
    )
    await db.delete(line)
    await db.flush()

    await _leave(db, craig, made["id"])
    assert (await _call(db, sam, "GET", f"watchlists/{made['id']}"))["canManage"] is True


async def test_a_watchlist_outlives_the_account_that_made_it(db: AsyncSession) -> None:
    craig, mark = await _person(db, "Craig"), await _person(db, "Mark")
    shared = await _make(db, craig, mark)
    alone = await _make(db, craig, mark)
    await _leave(db, mark, alone["id"])

    await hand_over_all(db, craig.id)

    assert (await db.get_one(Watchlist, shared["id"])).created_by == mark.id
    assert (await db.get_one(Watchlist, alone["id"])).deleted_at is not None
    # The erase itself takes their place on it; nothing here does.
    places = await db.scalar(
        select(func.count()).select_from(WatchlistMember).where(WatchlistMember.user_id == craig.id)
    )
    assert places == 2


async def test_erasing_its_maker_hands_the_watchlist_on(db: AsyncSession) -> None:
    craig, mark, sam = [await _person(db, n) for n in ("Craig", "Mark", "Sam")]
    made = await _make(db, sam, mark, craig)
    await _joined(db, made, craig, 3)
    sam.is_active = False
    await db.flush()

    plan = await plan_erase(db, sam)
    await erase(db, sam, craig, fingerprint=plan.fingerprint)
    await db.flush()

    watchlist = await db.get_one(Watchlist, made["id"], populate_existing=True)
    assert (watchlist.created_by, watchlist.deleted_at) == (craig.id, None)
    left = await db.scalars(
        select(WatchlistMember.user_id).where(WatchlistMember.watchlist_id == watchlist.id)
    )
    assert set(left) == {craig.id, mark.id}
