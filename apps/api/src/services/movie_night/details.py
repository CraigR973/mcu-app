"""Where a film's copies are, for the list and for the film a night chose."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.collection_item import CollectionItem, owned_copy


async def copy_places(
    db: AsyncSession, movie_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[CollectionItem]]:
    places: dict[uuid.UUID, list[CollectionItem]] = {}
    if movie_ids:
        for copy in await db.scalars(
            select(CollectionItem)
            .where(CollectionItem.movie_id.in_(movie_ids), owned_copy())
            .order_by(CollectionItem.created_at)
        ):
            places.setdefault(copy.movie_id, []).append(copy)
    return places
