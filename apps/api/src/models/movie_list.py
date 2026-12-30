"""The one movie list everybody shares, and who has upvoted what (AT2, #474).

A film is on the list while somebody's upvote on it still stands (`services/movie_list`). Upvotes
are removed by taking them back; one also stops counting, without being removed, once the film
next appears in that person's diary, so undoing the diary entry brings it back.
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import UTC_NOW, Base, UUIDPrimaryKeyMixin


class MovieListFilm(Base, UUIDPrimaryKeyMixin):
    """One film on the list, however it was named: from the shelf, or by its TMDB id."""

    __tablename__ = "movie_list_films"
    __table_args__ = (
        CheckConstraint(
            "movie_id IS NOT NULL OR tmdb_id IS NOT NULL", name="ck_movie_list_films_film"
        ),
        Index(
            "uq_movie_list_films_movie",
            "movie_id",
            unique=True,
            postgresql_where=text("movie_id IS NOT NULL"),
        ),
        Index(
            "uq_movie_list_films_tmdb",
            "tmdb_id",
            unique=True,
            postgresql_where=text("tmdb_id IS NOT NULL"),
        ),
    )

    movie_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("movies.id", ondelete="RESTRICT"), nullable=True
    )
    #: A film's TMDB id, never a series': the two are numbered separately.
    tmdb_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    poster_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    added_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True
    )
    created_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), nullable=False, server_default=UTC_NOW
    )


class MovieListVote(Base, UUIDPrimaryKeyMixin):
    """One person's upvote on one film."""

    __tablename__ = "movie_list_votes"
    __table_args__ = (UniqueConstraint("film_id", "user_id", name="uq_movie_list_vote"),)

    film_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("movie_list_films.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False
    )
    #: When it was given: a diary entry written from then on, for that day or later, spends it.
    voted_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), nullable=False, server_default=UTC_NOW
    )
