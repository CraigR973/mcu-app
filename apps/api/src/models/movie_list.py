"""Lists of films to watch, and who has upvoted what (AT2, #474; per night since AU2, #475).

A list belongs to one movie night or one watchlist, never both. A film is on it while somebody's
upvote on it still stands, or, for one that came with a copied night, while nobody has upvoted it
(`services/movie_list`). Upvotes are removed by taking them back; one
also stops counting, without being removed, once the film next appears in that person's diary,
so undoing the diary entry brings it back.
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    false,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import UTC_NOW, Base, UUIDPrimaryKeyMixin


class Watchlist(Base, UUIDPrimaryKeyMixin):
    """A standing list two or more people share, with no date (AU2, #475)."""

    __tablename__ = "watchlists"

    name: Mapped[str] = mapped_column(String(80), nullable=False)
    #: Chooses who is on it. Whoever made it, until they go (`services/watchlists.hand_over`).
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True
    )
    created_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), nullable=False, server_default=UTC_NOW
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)


class WatchlistMember(Base, UUIDPrimaryKeyMixin):
    """One person on one watchlist."""

    __tablename__ = "watchlist_members"
    __table_args__ = (UniqueConstraint("watchlist_id", "user_id", name="uq_watchlist_member"),)

    watchlist_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("watchlists.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False
    )


class MovieListFilm(Base, UUIDPrimaryKeyMixin):
    """One film on one list, however it was named: from the shelf, or by its TMDB id."""

    __tablename__ = "movie_list_films"
    __table_args__ = (
        CheckConstraint(
            "movie_id IS NOT NULL OR tmdb_id IS NOT NULL", name="ck_movie_list_films_film"
        ),
        CheckConstraint(
            "num_nonnulls(night_id, watchlist_id) = 1", name="ck_movie_list_films_list"
        ),
        Index(
            "uq_movie_list_films_night_movie",
            "night_id",
            "movie_id",
            unique=True,
            postgresql_where=text("night_id IS NOT NULL AND movie_id IS NOT NULL"),
        ),
        Index(
            "uq_movie_list_films_night_tmdb",
            "night_id",
            "tmdb_id",
            unique=True,
            postgresql_where=text("night_id IS NOT NULL AND tmdb_id IS NOT NULL"),
        ),
        Index(
            "uq_movie_list_films_watchlist_movie",
            "watchlist_id",
            "movie_id",
            unique=True,
            postgresql_where=text("watchlist_id IS NOT NULL AND movie_id IS NOT NULL"),
        ),
        Index(
            "uq_movie_list_films_watchlist_tmdb",
            "watchlist_id",
            "tmdb_id",
            unique=True,
            postgresql_where=text("watchlist_id IS NOT NULL AND tmdb_id IS NOT NULL"),
        ),
    )

    night_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("movie_night_sessions.id", ondelete="CASCADE"),
        nullable=True,
    )
    watchlist_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("watchlists.id", ondelete="CASCADE"), nullable=True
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
    #: Came with a copied night, so it stays with no upvote on it (#476).
    carried_over: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false())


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
