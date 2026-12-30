"""Wire models for the one movie list (AT2, #474)."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel, Field

from src.schemas.movie_night import CopyPlaceResponse, PersonResponse


class ListFilmResponse(BaseModel):
    id: uuid.UUID
    #: Null for a film nobody owns that has no page here.
    movieId: uuid.UUID | None = None
    tmdbId: int | None = None
    title: str
    year: int | None = None
    posterPath: str | None = None
    runtimeMinutes: int | None = None
    #: Where each owned copy is; empty for a film not on the shelf.
    places: list[CopyPlaceResponse] = []
    owned: bool = False
    #: Who has upvoted it, the caller first, then by name. Never empty on the list.
    upvotes: list[PersonResponse]
    mine: bool
    #: With a night named: how many of the upvotes are from people coming to it.
    goingUpvotes: int | None = Field(default=None, ge=0)


class MovieListResponse(BaseModel):
    """The list, in the order it is shown."""

    items: list[ListFilmResponse]
    total: int = Field(ge=0)
    #: The film just added or upvoted by that write, so the page can say where it went.
    addedId: uuid.UUID | None = None
    #: Somebody's upvote already stood on it, so adding it was an upvote.
    alreadyThere: bool = False


class UpvoteRequest(BaseModel):
    on: bool


class IdeaResponse(BaseModel):
    movieId: uuid.UUID
    tmdbId: int | None = None
    title: str
    year: int | None = None
    posterPath: str | None = None
    reason: Literal["worthARewatch", "inNeitherDiary"]


class IdeaListResponse(BaseModel):
    """Films to consider "if you're stuck": none is on the list until somebody adds it."""

    items: list[IdeaResponse]
    total: int = Field(ge=0)
