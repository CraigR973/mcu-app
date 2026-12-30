"""Watchlists: lists two or more people share, seen only by them (AU2, #475)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import delete, select

from src.auth import CurrentUser, SignedInUser
from src.clock import utcnow
from src.models.movie_list import Watchlist, WatchlistMember
from src.models.profile import Profile
from src.routers.movie_night import _CAN_BE_SENT
from src.routers.movies import Database
from src.schemas.movie_list import (
    WatchlistCreateRequest,
    WatchlistListResponse,
    WatchlistResponse,
    WatchlistUpdateRequest,
)
from src.schemas.movie_night import PersonResponse
from src.services.movie_list import OnList, standing_votes
from src.services.watchlists import watchlist_of, watchlists_of

router = APIRouter(prefix="/api/v1", tags=["watchlists"])


async def _response(db: Database, watchlist: Watchlist, reader: Profile) -> WatchlistResponse:
    people = (
        await db.execute(
            select(Profile.id, Profile.display_name)
            .join(WatchlistMember, WatchlistMember.user_id == Profile.id)
            .where(WatchlistMember.watchlist_id == watchlist.id, Profile.deleted_at.is_(None))
        )
    ).all()
    films = await standing_votes(db, OnList(watchlist_id=watchlist.id))
    return WatchlistResponse(
        id=watchlist.id,
        name=watchlist.name,
        people=[
            PersonResponse(id=person_id, displayName=name)
            for person_id, name in sorted(people, key=lambda p: (p[0] != reader.id, p[1]))
        ],
        films=len({film.id for film, _, _, _ in films}),
        canManage=watchlist.created_by == reader.id,
    )


async def _others(db: Database, user: Profile, user_ids: list[uuid.UUID]) -> set[uuid.UUID]:
    """Exactly the people named who can sign in, never the caller; at least one."""
    wanted = set(user_ids) - {user.id}
    found = set(await db.scalars(select(Profile.id).where(*_CAN_BE_SENT, Profile.id.in_(wanted))))
    if not wanted or found != wanted:
        raise HTTPException(422, detail="Choose who else is on the watchlist")
    return wanted


def _name(name: str) -> str:
    if not name.strip():
        raise HTTPException(422, detail="Give the watchlist a name")
    return name.strip()


async def _mine(db: Database, watchlist_id: uuid.UUID, user: Profile) -> Watchlist:
    watchlist = await watchlist_of(db, watchlist_id, user.id)
    if watchlist is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Watchlist not found")
    return watchlist


async def _managed(db: Database, watchlist_id: uuid.UUID, user: Profile) -> Watchlist:
    watchlist = await _mine(db, watchlist_id, user)
    if watchlist.created_by != user.id:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, detail="Only whoever made the watchlist can do that"
        )
    return watchlist


@router.get("/watchlists", response_model=WatchlistListResponse)
async def read_watchlists(user: CurrentUser, db: Database) -> WatchlistListResponse:
    items = [await _response(db, found, user) for found in await watchlists_of(db, user.id)]
    people = (
        await db.execute(
            select(Profile.id, Profile.display_name)
            .where(*_CAN_BE_SENT, Profile.id != user.id)
            .order_by(Profile.display_name)
        )
    ).all()
    return WatchlistListResponse(
        items=items,
        total=len(items),
        people=[PersonResponse(id=person_id, displayName=name) for person_id, name in people],
    )


@router.post("/watchlists", response_model=WatchlistResponse, status_code=status.HTTP_201_CREATED)
async def create_watchlist(
    payload: WatchlistCreateRequest, user: SignedInUser, db: Database
) -> WatchlistResponse:
    others = await _others(db, user, payload.userIds)
    watchlist = Watchlist(id=uuid.uuid4(), name=_name(payload.name), created_by=user.id)
    db.add(watchlist)
    await db.flush()
    for person_id in (user.id, *others):
        db.add(WatchlistMember(id=uuid.uuid4(), watchlist_id=watchlist.id, user_id=person_id))
    await db.commit()
    await db.refresh(watchlist)
    return await _response(db, watchlist, user)


@router.get("/watchlists/{watchlist_id}", response_model=WatchlistResponse)
async def read_watchlist(
    watchlist_id: uuid.UUID, user: CurrentUser, db: Database
) -> WatchlistResponse:
    return await _response(db, await _mine(db, watchlist_id, user), user)


@router.patch("/watchlists/{watchlist_id}", response_model=WatchlistResponse)
async def update_watchlist(
    watchlist_id: uuid.UUID, payload: WatchlistUpdateRequest, user: SignedInUser, db: Database
) -> WatchlistResponse:
    watchlist = await _managed(db, watchlist_id, user)
    if payload.name is not None:
        watchlist.name = _name(payload.name)
    if payload.userIds is not None:
        others = await _others(db, user, payload.userIds)
        await db.execute(
            delete(WatchlistMember).where(WatchlistMember.watchlist_id == watchlist.id)
        )
        for person_id in (user.id, *others):
            db.add(WatchlistMember(id=uuid.uuid4(), watchlist_id=watchlist.id, user_id=person_id))
    await db.commit()
    await db.refresh(watchlist)
    return await _response(db, watchlist, user)


@router.delete("/watchlists/{watchlist_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_watchlist(watchlist_id: uuid.UUID, user: SignedInUser, db: Database) -> None:
    watchlist = await _managed(db, watchlist_id, user)
    watchlist.deleted_at = utcnow()
    await db.commit()
