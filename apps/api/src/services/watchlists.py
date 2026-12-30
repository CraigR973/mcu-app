"""Watchlists: who is on which (AU2, #475). Only those on one see it."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.movie_list import Watchlist, WatchlistMember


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
    db: AsyncSession, watchlist_id: uuid.UUID, user_id: uuid.UUID
) -> Watchlist | None:
    """One watchlist, if this person is on it."""
    found: Watchlist | None = await db.scalar(
        select(Watchlist)
        .join(WatchlistMember, WatchlistMember.watchlist_id == Watchlist.id)
        .where(
            Watchlist.id == watchlist_id,
            WatchlistMember.user_id == user_id,
            Watchlist.deleted_at.is_(None),
        )
    )
    return found
