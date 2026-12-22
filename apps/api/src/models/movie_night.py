"""Movie night — §8.3's sessions and §8.4's votes.

**There is no matches table.** Everyone who is in picking the same film is a fact about the votes,
and a stored copy is a second source of truth that a deleted vote can leave stale — gotcha
1b is this project's record of what that costs. `announced_at_utc` on the votes is the only
derived state kept, and it exists solely so a match is announced once.
"""

import secrets
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import UTC_NOW, Base, UpdatedAtMixin, UUIDPrimaryKeyMixin

SESSION_STATUSES = ("open", "ended")

#: 128 bits, matching the floor Batch 27 settled on (`DECISIONS.md` #83) after §6.26's
#: 32-bit example turned out to be enumerable in an afternoon.
INVITE_TOKEN_BYTES = 16


def new_invite_token() -> str:
    return secrets.token_urlsafe(INVITE_TOKEN_BYTES)


class MovieNightSession(Base, UUIDPrimaryKeyMixin, UpdatedAtMixin):
    """One sitting — §8.3."""

    __tablename__ = "movie_night_sessions"
    __table_args__ = (
        CheckConstraint(
            "(settled_suggestion_id IS NULL) = (settled_at_utc IS NULL)",
            name="ck_movie_night_sessions_settled",
        ),
        CheckConstraint(
            "settled_late_at_utc IS NULL OR settled_suggestion_id IS NOT NULL",
            name="ck_movie_night_sessions_settled_late",
        ),
    )

    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False
    )

    #: The invite URL's whole credential. Checked against a live, unfinished session — an
    #: invite is not a password, and a link that still worked next month would be worse.
    invite_token: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, default=new_invite_token
    )

    #: §8.3's "session creation with filters", in Batch 12's smart-collection shape. A
    #: second filter language would be two things to keep in step.
    filters: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)

    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")

    #: Batch X12a (UX48-05): the film at the head of the night: the one settled on, or else the
    #: latest everyone who is in agrees on, or none. The votes stay the truth while a night is open
    #: (`agreement.agreed_films`): this is worked out again from them, with the night's row held,
    #: at every change (`sessions.take_stock`, AL4, #422), and is what a night that has ended
    #: keeps. **No foreign key, deliberately:** a suggestion
    #: already points at its session, and a second constraint the other way is a cycle the
    #: restore drill refuses (it orders tables by foreign keys, `docs/restore-runbook.md`).
    #: Suggestions go only with their session, and a read that finds none shows no match.
    #: Migration 061.
    matched_suggestion_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    planned_start_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), nullable=True
    )
    ended_at_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    #: AE10 (#355): the film that was logged as watched, and when it first was. Since AL5 (#422)
    #: what each person said is on their own row (``MovieNightParticipant.watched``); a night
    #: logged before that has only these, and spoke for everyone who was in. No foreign key, for
    #: the reason ``matched_suggestion_id`` has none. Migration 078.
    logged_suggestion_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    logged_at_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)

    #: AL4 (#422): the film "Watch this tonight" settled on, when, and whose tap it was. Picking
    #: is closed while there is one; "Choose another film" clears all three. No foreign key on the
    #: suggestion, for the reason ``matched_suggestion_id`` has none. Migration 087.
    settled_suggestion_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    settled_at_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    settled_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("profiles.id", ondelete="SET NULL", name="fk_movie_night_sessions_settled_by"),
        nullable=True,
    )
    #: AO1 (#434): when the film was said after the night closed, by the first answer to "Did you
    #: watch it?": then ``settled_at_utc`` is the evening's own time, and ``settled_by`` is null
    #: for the night's only match, taken by rule. Taking that answer back takes the film back too.
    #: Migration 091.
    settled_late_at_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), nullable=True
    )

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"<MovieNightSession {self.id} {self.status}>"


class MovieNightParticipant(Base, UUIDPrimaryKeyMixin):
    """Somebody in the session. Joining twice is the same person."""

    __tablename__ = "movie_night_participants"
    __table_args__ = (UniqueConstraint("session_id", "user_id", name="uq_movie_night_participant"),)

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("movie_night_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False
    )
    joined_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), nullable=False, server_default=UTC_NOW
    )
    #: AE10 (#355): when this person last had the night open — its reads, votes and
    #: suggestions stamp it — so the others can see "choosing now". Null until they open it.
    #: Migration 078.
    last_seen_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    #: AL4 (#422): when this person said they can't make it, and when they finished picking. Each
    #: is cleared by changing their mind, and both by picking again. Migration 087.
    cant_make_it_at_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), nullable=True
    )
    done_at_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    #: AL5 (#422): the day after, whether they watched the film settled on, null until they or
    #: somebody answering for everyone have said; whose answer it was, so that person can take it
    #: back; and the viewing it wrote, null when they did not watch it or already had one for that
    #: evening. Migration 088.
    watched: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    watched_said_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("profiles.id", ondelete="SET NULL", name="fk_movie_night_participants_said_by"),
        nullable=True,
    )
    viewing_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("watch_log.id", ondelete="SET NULL", name="fk_movie_night_participants_viewing"),
        nullable=True,
    )


class MovieNightSuggestion(Base, UUIDPrimaryKeyMixin):
    """A film somebody put forward for this session — Batch S7, snag 6.

    **Batch 35 had no suggestion concept at all.** `candidate_movies` dealt a random deck
    from `movies`, so a film outside the Archive could never appear and nobody could put
    one forward. `DECISIONS.md` #157: *"anyone suggests films, everyone votes on anyone's
    suggestion, films outside the Archive are allowed"*.

    **Exactly one of `movie_id` and `tmdb_id`**, enforced by a CHECK. A film on the shelf
    is a `movies` row and reads its metadata from there; a film nobody owns is a TMDB id
    plus the title and poster captured at the moment it was suggested, because there is no
    row to read them back from.
    """

    __tablename__ = "movie_night_suggestions"

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("movie_night_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    #: ``SET NULL``: the suggestion outlives whoever made it. Who put a film forward is
    #: shown on its card, so losing the person should not lose the film.
    suggested_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True
    )

    #: ``RESTRICT``, matching `watch_log.movie_id` rather than a cascade: a suggestion is
    #: something a person did, not a fact about the film.
    movie_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("movies.id", ondelete="RESTRICT"), nullable=True
    )
    tmdb_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    poster_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    overview: Mapped[str | None] = mapped_column(Text, nullable=True)
    #: AA5: metadata for a TMDB-only suggestion, without making a catalogue film.
    runtime_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    imdb_id: Mapped[str | None] = mapped_column(String(20), nullable=True)
    metadata_checked_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), nullable=True
    )
    imdb_ratings_id: Mapped[str | None] = mapped_column(String(20), nullable=True)
    imdb_rating: Mapped[Decimal | None] = mapped_column(Numeric(), nullable=True)
    imdb_vote_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    imdb_ratings_checked_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), nullable=True
    )

    created_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), nullable=False, server_default=UTC_NOW
    )

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"<MovieNightSuggestion {self.title}>"


class MovieNightVote(Base, UUIDPrimaryKeyMixin):
    """One swipe — §8.4."""

    __tablename__ = "movie_night_votes"
    __table_args__ = (
        UniqueConstraint("session_id", "user_id", "movie_id", name="uq_movie_night_vote"),
    )

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("movie_night_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False
    )
    #: Batch S7 relaxed this to nullable: **a film outside the Archive has no `movies`
    #: row to point at.** Every pre-S7 vote still carries one, and the backfill in
    #: migration 033 gave each of them a suggestion too, so the two sessions that were
    #: open at the time kept working rather than becoming history.
    movie_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("movies.id", ondelete="CASCADE"), nullable=True
    )

    #: Batch S7. **What the vote is actually about.** A CHECK requires one of this and
    #: `movie_id` to be set — not `suggestion_id NOT NULL`, which would refuse the legacy
    #: shape the migration just filled in, and a constraint that only holds because a
    #: backfill happened to succeed fails on the one database where it did not.
    suggestion_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("movie_night_suggestions.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    liked: Mapped[bool] = mapped_column(Boolean, nullable=False)

    #: When this person was told that the film is a match, so each is told once however many
    #: times anybody reloads. Taking the pick back clears it: the film may match again.
    announced_at_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), nullable=True
    )

    created_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), nullable=False, server_default=UTC_NOW
    )

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"<MovieNightVote {self.user_id} {'liked' if self.liked else 'passed'}>"


__all__ = [
    "INVITE_TOKEN_BYTES",
    "SESSION_STATUSES",
    "MovieNightParticipant",
    "MovieNightSession",
    "MovieNightVote",
    "new_invite_token",
]
