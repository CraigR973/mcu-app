"""The ten films offered to whoever is stuck for an idea — AE10's proposal B (#355), AT2 (#474).

**Ten, and each there for a reason:** up to ``REWATCH_SLOTS`` films somebody rated 4½ or 5, and
the rest films in nobody's diary. Until AT2 each night opened with them; now none is on the list
until somebody adds it.

**"In nobody's diary" is not "unseen"**: the app says what it knows, that no viewing is logged.
"""

from __future__ import annotations

import uuid
from collections.abc import Collection
from decimal import Decimal
from typing import Literal

from sqlalchemy import ColumnElement, Text, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.collection_item import owned_film
from src.models.movie import Movie
from src.models.watch_log import WatchLog

#: How many films a night is dealt, and how many of them may be someone's "Worth a rewatch".
DEAL_SIZE = 10
REWATCH_SLOTS = 4
#: Home's threshold for "Worth a rewatch" (`routers/highlights.TOP_RATING`): 4½ stars or 5.
WORTH_A_REWATCH = Decimal("4.5")

DealtAs = Literal["worthARewatch", "inNeitherDiary"]


def _their_viewings(people: list[uuid.UUID]) -> list[ColumnElement[bool]]:
    """Live viewings of this film by somebody in ``people``.

    A viewing whose own TMDB id names another film is not evidence this one was watched (the
    namesake guard `details.people_history` applies), so it does not count either way.
    """
    return [
        WatchLog.movie_id == Movie.id,
        WatchLog.user_id.in_(people),
        WatchLog.deleted_at.is_(None),
        or_(
            WatchLog.tmdb_id.is_(None),
            Movie.tmdb_id.is_(None),
            WatchLog.tmdb_id == Movie.tmdb_id,
        ),
    ]


def watched_by(people: list[uuid.UUID]) -> ColumnElement[bool]:
    """Somebody in ``people`` has a live viewing of this film."""
    return exists(select(WatchLog.id).where(*_their_viewings(people)))


def rated_worth_a_rewatch(people: list[uuid.UUID]) -> ColumnElement[bool]:
    """Somebody in ``people`` rated this film 4½ or 5 on a live viewing."""
    return exists(
        select(WatchLog.id).where(
            *_their_viewings(people), WatchLog.personal_rating >= WORTH_A_REWATCH
        )
    )


def _shelf() -> list[ColumnElement[bool]]:
    """The shelf, less TV."""
    return [
        Movie.deleted_at.is_(None),
        owned_film(),
        or_(Movie.media_type.is_(None), Movie.media_type != "tv"),
    ]


async def dealt_films(
    db: AsyncSession,
    *,
    seed: str,
    people: list[uuid.UUID],
    without: Collection[uuid.UUID | None] = (),
    limit: int = DEAL_SIZE,
) -> list[tuple[Movie, DealtAs]]:
    """Up to ``limit`` films from the shelf, with why each is there, best reasons first.

    ``people`` are everyone who uses the app: their ratings make "Worth a rewatch", and their
    diaries decide "in nobody's diary". ``without`` are films on the list already. The shuffle
    is fixed by ``seed``, so everyone sees the same ten until it changes.
    """
    shuffle = func.md5(func.concat(seed, func.cast(Movie.id, Text)))
    base = [*_shelf(), Movie.id.not_in([movie_id for movie_id in without if movie_id])]

    rewatch: list[Movie] = []
    if people:
        rewatch = list(
            await db.scalars(
                select(Movie)
                .where(*base, rated_worth_a_rewatch(people))
                .order_by(shuffle)
                .limit(min(REWATCH_SLOTS, limit))
            )
        )

    unseen_query = select(Movie).where(*base)
    if people:
        unseen_query = unseen_query.where(~watched_by(people))
    unseen = list(await db.scalars(unseen_query.order_by(shuffle).limit(limit - len(rewatch))))
    return [(movie, "worthARewatch") for movie in rewatch] + [
        (movie, "inNeitherDiary") for movie in unseen
    ]
