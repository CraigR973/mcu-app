"""Watchlists: who is on which (AU2, #475). Only those on one see it.

**Being added is written down, not pushed** (AV2, #479): one row in the person's own notifications,
never sent, which Home reads as a line until they open the watchlist. The row stays while they are
on it, so it also says since when: whoever has none was there from the start.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import and_, delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.clock import utcnow
from src.models.movie_list import Watchlist, WatchlistMember
from src.models.notification import (
    SUPPRESSED_ON_HOME,
    SUPPRESSED_SEEN_ON_HOME,
    Notification,
    NotificationCategory,
    NotificationStatus,
)
from src.models.profile import Profile


async def watchlists_of(db: AsyncSession, user_id: uuid.UUID) -> list[Watchlist]:
    return list(
        await db.scalars(
            select(Watchlist)
            .join(WatchlistMember, WatchlistMember.watchlist_id == Watchlist.id)
            .where(WatchlistMember.user_id == user_id, Watchlist.deleted_at.is_(None))
            .order_by(Watchlist.created_at_utc, Watchlist.name, Watchlist.id)
        )
    )


async def watchlist_of(
    db: AsyncSession, watchlist_id: uuid.UUID, user_id: uuid.UUID, *, hold: bool = False
) -> Watchlist | None:
    """One watchlist, if this person is on it. ``hold`` keeps it for the caller's transaction, so
    two people changing who is on it go one after the other."""
    query = (
        select(Watchlist)
        .join(WatchlistMember, WatchlistMember.watchlist_id == Watchlist.id)
        .where(
            Watchlist.id == watchlist_id,
            WatchlistMember.user_id == user_id,
            Watchlist.deleted_at.is_(None),
        )
    )
    if hold:
        # The watchlist first and alone, then who is on it, read once it is held.
        await db.execute(select(Watchlist.id).where(Watchlist.id == watchlist_id).with_for_update())
        query = query.execution_options(populate_existing=True)
    found: Watchlist | None = await db.scalar(query)
    return found


def added_key(watchlist_id: uuid.UUID, user_id: uuid.UUID) -> str:
    return f"watchlist-added:{watchlist_id}:{user_id}"


async def people_on(db: AsyncSession, watchlist_id: uuid.UUID) -> set[uuid.UUID]:
    return set(
        await db.scalars(
            select(WatchlistMember.user_id).where(WatchlistMember.watchlist_id == watchlist_id)
        )
    )


async def add_people(
    db: AsyncSession,
    watchlist: Watchlist,
    user_ids: Iterable[uuid.UUID],
    *,
    now: datetime | None = None,
) -> None:
    """Put people on a watchlist, with a line on each one's Home. The caller commits."""
    for user_id in user_ids:
        db.add(WatchlistMember(id=uuid.uuid4(), watchlist_id=watchlist.id, user_id=user_id))
        db.add(
            Notification(
                id=uuid.uuid4(),
                user_id=user_id,
                category=NotificationCategory.movie_night.value,
                status=NotificationStatus.suppressed.value,
                suppressed_reason=SUPPRESSED_ON_HOME,
                title=f"You were added to {watchlist.name}",
                body="A watchlist: films to see together, with no date.",
                url=f"/movie-night/watchlists/{watchlist.id}",
                dedupe_key=added_key(watchlist.id, user_id),
                created_at_utc=now or utcnow(),
            )
        )
    await db.flush()


async def take_off(db: AsyncSession, watchlist: Watchlist, user_ids: Iterable[uuid.UUID]) -> None:
    """Take people off a watchlist. The films they added, and their upvotes, stay on it for the
    others. The caller commits."""
    gone = list(user_ids)
    await db.execute(
        delete(WatchlistMember).where(
            WatchlistMember.watchlist_id == watchlist.id, WatchlistMember.user_id.in_(gone)
        )
    )
    await db.execute(
        delete(Notification).where(
            Notification.dedupe_key.in_([added_key(watchlist.id, user_id) for user_id in gone])
        )
    )


async def hand_over(db: AsyncSession, watchlist: Watchlist, *, leaving: uuid.UUID) -> None:
    """Its maker is going: whoever has been on it longest takes over, somebody who can use the app
    before somebody paused. With nobody left, it goes too. The caller commits."""
    heir = await db.scalar(
        select(Profile.id)
        .join(WatchlistMember, WatchlistMember.user_id == Profile.id)
        .outerjoin(
            Notification,
            Notification.dedupe_key == func.concat(f"watchlist-added:{watchlist.id}:", Profile.id),
        )
        .where(
            WatchlistMember.watchlist_id == watchlist.id,
            Profile.id != leaving,
            Profile.deleted_at.is_(None),
        )
        .order_by(
            Profile.is_active.desc(),
            Notification.created_at_utc.asc().nulls_first(),
            Profile.display_name,
            Profile.id,
        )
        .limit(1)
    )
    watchlist.created_by = heir
    if heir is None:
        watchlist.deleted_at = utcnow()
    await db.flush()


async def hand_over_all(db: AsyncSession, person_id: uuid.UUID) -> None:
    """Every watchlist this person made, before their account goes. The caller commits."""
    for watchlist in await db.scalars(
        select(Watchlist)
        .where(Watchlist.created_by == person_id, Watchlist.deleted_at.is_(None))
        .with_for_update()
    ):
        await hand_over(db, watchlist, leaving=person_id)


async def leave(db: AsyncSession, watchlist: Watchlist, user_id: uuid.UUID) -> None:
    """Off a watchlist, by your own choice. The caller holds it, and commits."""
    if watchlist.created_by == user_id or await people_on(db, watchlist.id) == {user_id}:
        await hand_over(db, watchlist, leaving=user_id)
    await take_off(db, watchlist, [user_id])


async def opened(db: AsyncSession, watchlist: Watchlist, user_id: uuid.UUID) -> None:
    """They have it open, so it leaves their Home. The caller commits."""
    await db.execute(
        update(Notification)
        .where(
            Notification.dedupe_key == added_key(watchlist.id, user_id),
            Notification.suppressed_reason == SUPPRESSED_ON_HOME,
        )
        .values(suppressed_reason=SUPPRESSED_SEEN_ON_HOME)
    )


@dataclass(frozen=True)
class Added:
    """A watchlist somebody was put on and has not opened."""

    watchlist: Watchlist
    with_names: list[str]


async def not_opened(db: AsyncSession, person: Profile) -> list[Added]:
    """The newest first. Reads only."""
    found = await db.scalars(
        select(Watchlist)
        .join(
            WatchlistMember,
            and_(
                WatchlistMember.watchlist_id == Watchlist.id, WatchlistMember.user_id == person.id
            ),
        )
        .join(
            Notification,
            Notification.dedupe_key
            == func.concat("watchlist-added:", Watchlist.id, f":{person.id}"),
        )
        .where(Watchlist.deleted_at.is_(None), Notification.suppressed_reason == SUPPRESSED_ON_HOME)
        .order_by(Notification.created_at_utc.desc(), Watchlist.id)
    )
    return [
        Added(
            watchlist,
            list(
                await db.scalars(
                    select(Profile.display_name)
                    .join(WatchlistMember, WatchlistMember.user_id == Profile.id)
                    .where(
                        WatchlistMember.watchlist_id == watchlist.id,
                        Profile.id != person.id,
                        Profile.deleted_at.is_(None),
                    )
                    .order_by(Profile.display_name)
                )
            ),
        )
        for watchlist in found.all()
    ]
