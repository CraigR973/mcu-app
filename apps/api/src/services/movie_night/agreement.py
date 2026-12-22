"""What the people who are in agree on — AL4 (#422).

**Worked out from the votes every time, never stored.** A match is a film picked by everyone who
is in, at least two of them, so it changes with who is in as well as with the picks: somebody
opening the night for the first time has a say in it, somebody who can't make it no longer has,
and a pick taken back takes its film out. Anything kept beside the votes would be a second answer
to the same question (gotcha 1b).

**Nobody's picks are told while anyone is choosing.** A film everyone picked gives nothing away.
The closest films do, so they are read only once everyone who is in has finished
(`sessions.everyone_done`), and only by somebody who is in.
"""

from __future__ import annotations

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from typing import Any

from sqlalchemy import ColumnElement, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.movie_night import MovieNightSuggestion, MovieNightVote


def list_order() -> tuple[ColumnElement[Any], ...]:
    """The order everyone sees the list in: people's ideas, the newest at the top, then the films
    the night dealt, in the order it dealt them (AL2)."""
    put_forward_at = case(
        (MovieNightSuggestion.suggested_by.is_not(None), MovieNightSuggestion.created_at_utc)
    )
    return (
        put_forward_at.desc().nulls_last(),
        MovieNightSuggestion.created_at_utc.asc(),
        # A night dealt before AL2 gave its ten one time between them.
        MovieNightSuggestion.id.asc(),
    )


@dataclass(frozen=True)
class Agreed:
    """A film everyone who is in has picked, and whether any of them has not been told so yet."""

    film: MovieNightSuggestion
    news: bool


async def agreed_films(
    db: AsyncSession, *, session_id: uuid.UUID, who: Collection[uuid.UUID]
) -> list[Agreed]:
    """Every film all of ``who`` have picked: what is news first, then the latest agreed."""
    # One person is not a movie night: a "match" for somebody picking alone would be telling
    # them that they agree with themselves.
    if len(who) < 2:
        return []
    picked = (
        select(
            MovieNightVote.suggestion_id.label("film"),
            func.bool_or(MovieNightVote.announced_at_utc.is_(None)).label("news"),
            func.max(MovieNightVote.announced_at_utc).label("told_at"),
        )
        .where(
            MovieNightVote.session_id == session_id,
            MovieNightVote.liked.is_(True),
            MovieNightVote.user_id.in_(who),
        )
        .group_by(MovieNightVote.suggestion_id)
        .having(func.count(func.distinct(MovieNightVote.user_id)) == len(who))
        .subquery()
    )
    rows = await db.execute(
        select(MovieNightSuggestion, picked.c.news)
        .join(picked, picked.c.film == MovieNightSuggestion.id)
        .order_by(picked.c.news.desc(), picked.c.told_at.desc().nulls_last(), *list_order())
    )
    return [Agreed(film=film, news=news) for film, news in rows.tuples()]


async def closest_films(
    db: AsyncSession, *, session_id: uuid.UUID, who: Collection[uuid.UUID]
) -> list[tuple[MovieNightSuggestion, set[uuid.UUID]]]:
    """The films most of ``who`` picked, with who did: every film level on the most picks."""
    picks: dict[uuid.UUID, set[uuid.UUID]] = {}
    for film, person in (
        await db.execute(
            select(MovieNightVote.suggestion_id, MovieNightVote.user_id).where(
                MovieNightVote.session_id == session_id,
                MovieNightVote.liked.is_(True),
                MovieNightVote.user_id.in_(who),
            )
        )
    ).tuples():
        if film is not None:
            picks.setdefault(film, set()).add(person)
    if not picks:
        return []
    most = max(len(people) for people in picks.values())
    nearest = [film for film, people in picks.items() if len(people) == most]
    films = await db.scalars(
        select(MovieNightSuggestion)
        .where(MovieNightSuggestion.id.in_(nearest))
        .order_by(*list_order())
    )
    return [(film, picks[film.id]) for film in films]


async def lapsed_for(
    db: AsyncSession,
    *,
    session_id: uuid.UUID,
    person: uuid.UUID,
    agreed: Collection[uuid.UUID],
) -> list[MovieNightSuggestion]:
    """Films ``person`` picked and was told were a match, which no longer are: somebody took their
    pick back, or somebody else is in now. Their own phone may still say otherwise."""
    return list(
        await db.scalars(
            select(MovieNightSuggestion)
            .join(MovieNightVote, MovieNightVote.suggestion_id == MovieNightSuggestion.id)
            .where(
                MovieNightVote.session_id == session_id,
                MovieNightVote.user_id == person,
                MovieNightVote.liked.is_(True),
                MovieNightVote.announced_at_utc.is_not(None),
                MovieNightSuggestion.id.not_in(agreed),
            )
            .order_by(*list_order())
        )
    )


async def most_picked(
    db: AsyncSession, *, session_id: uuid.UUID, who: Collection[uuid.UUID], limit: int = 3
) -> list[MovieNightSuggestion]:
    """AO1 (#434): the films most of ``who`` picked, at most ``limit`` of them, for a night nobody
    settled and nothing matched: the most picks first, and a tie to the film picked first."""
    if not who:
        return []
    counted = (
        select(
            MovieNightVote.suggestion_id.label("film"),
            func.count(func.distinct(MovieNightVote.user_id)).label("pickers"),
            func.min(MovieNightVote.created_at_utc).label("first"),
        )
        .where(
            MovieNightVote.session_id == session_id,
            MovieNightVote.liked.is_(True),
            MovieNightVote.user_id.in_(who),
            MovieNightVote.suggestion_id.is_not(None),
        )
        .group_by(MovieNightVote.suggestion_id)
        .subquery()
    )
    return list(
        await db.scalars(
            select(MovieNightSuggestion)
            .join(counted, counted.c.film == MovieNightSuggestion.id)
            .order_by(counted.c.pickers.desc(), counted.c.first.asc(), MovieNightSuggestion.id)
            .limit(limit)
        )
    )
