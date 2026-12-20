"""AL4 (#422): who is in a movie night, who has finished picking, and the film settled on.

Five nullable columns, no table, nothing backfilled, so every night reads as it did:

- ``movie_night_participants.cant_make_it_at_utc``: when this person said they can't make it.
  Null while they can, and again when they change their mind.
- ``movie_night_participants.done_at_utc``: when they finished picking. Null while they choose.
- ``movie_night_sessions.settled_suggestion_id``, ``settled_at_utc`` and ``settled_by``: the film
  "Watch this tonight" settled on, when, and whose tap it was. A film and its time come and go
  together, which a check holds. ``settled_suggestion_id`` has no foreign key, as with
  ``matched_suggestion_id`` (migration 061): a suggestion already points at its session, and a
  second constraint the other way is a cycle the restore drill refuses.

None of them is a credential. Granted to both roles column by column, guarded for CI's database,
which has neither: ``invite_token`` on ``movie_night_sessions`` must stay unreadable. The
downgrade drops the five columns.

Revision ID: 087
Revises: 086
Create Date: 2026-12-20
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "087"
down_revision: str | None = "086"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _grant(table: str, columns: str) -> None:
    op.execute(
        "DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'mcu_readonly') THEN "
        f"GRANT SELECT ({columns}) ON {table} TO mcu_readonly; END IF; "
        "IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'mcu_backup') THEN "
        f"GRANT SELECT ({columns}) ON {table} TO mcu_backup; END IF; "
        "END $$"
    )


def upgrade() -> None:
    for column in ("cant_make_it_at_utc", "done_at_utc"):
        op.add_column(
            "movie_night_participants",
            sa.Column(column, sa.DateTime(timezone=False), nullable=True),
        )
    op.add_column(
        "movie_night_sessions",
        sa.Column("settled_suggestion_id", UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "movie_night_sessions",
        sa.Column("settled_at_utc", sa.DateTime(timezone=False), nullable=True),
    )
    op.add_column(
        "movie_night_sessions",
        sa.Column(
            "settled_by",
            UUID(as_uuid=True),
            sa.ForeignKey(
                "profiles.id", ondelete="SET NULL", name="fk_movie_night_sessions_settled_by"
            ),
            nullable=True,
        ),
    )
    op.create_check_constraint(
        "ck_movie_night_sessions_settled",
        "movie_night_sessions",
        "(settled_suggestion_id IS NULL) = (settled_at_utc IS NULL)",
    )
    _grant("movie_night_participants", "cant_make_it_at_utc, done_at_utc")
    _grant("movie_night_sessions", "settled_suggestion_id, settled_at_utc, settled_by")


def downgrade() -> None:
    op.drop_constraint("ck_movie_night_sessions_settled", "movie_night_sessions", type_="check")
    op.drop_column("movie_night_sessions", "settled_by")
    op.drop_column("movie_night_sessions", "settled_at_utc")
    op.drop_column("movie_night_sessions", "settled_suggestion_id")
    op.drop_column("movie_night_participants", "done_at_utc")
    op.drop_column("movie_night_participants", "cant_make_it_at_utc")
