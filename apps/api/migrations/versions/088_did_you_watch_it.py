"""AL5 (#422): what each person on a movie night said the day after, to "Did you watch it?".

Three nullable columns on ``movie_night_participants``, no table, nothing backfilled, so every
night reads as it did:

- ``watched``: whether they watched the film settled on. Null until they, or somebody answering for
  everyone, have said.
- ``watched_said_by``: whose answer it was, so whoever gave it can take back exactly that.
- ``viewing_id``: the viewing that answer wrote in their diary. Null when they did not watch it, or
  already had one for that evening (a Letterboxd diary is read each morning).

None of them is a credential. Granted to both roles column by column, guarded for CI's database,
which has neither (#268). The downgrade drops the three columns; the viewings stay in the diaries.

Revision ID: 088
Revises: 087
Create Date: 2026-12-20
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "088"
down_revision: str | None = "087"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLE = "movie_night_participants"
COLUMNS = "watched, watched_said_by, viewing_id"


def upgrade() -> None:
    op.add_column(TABLE, sa.Column("watched", sa.Boolean(), nullable=True))
    op.add_column(
        TABLE,
        sa.Column(
            "watched_said_by",
            UUID(as_uuid=True),
            sa.ForeignKey(
                "profiles.id", ondelete="SET NULL", name="fk_movie_night_participants_said_by"
            ),
            nullable=True,
        ),
    )
    op.add_column(
        TABLE,
        sa.Column(
            "viewing_id",
            UUID(as_uuid=True),
            sa.ForeignKey(
                "watch_log.id", ondelete="SET NULL", name="fk_movie_night_participants_viewing"
            ),
            nullable=True,
        ),
    )
    op.execute(
        "DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'mcu_readonly') THEN "
        f"GRANT SELECT ({COLUMNS}) ON {TABLE} TO mcu_readonly; END IF; "
        "IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'mcu_backup') THEN "
        f"GRANT SELECT ({COLUMNS}) ON {TABLE} TO mcu_backup; END IF; "
        "END $$"
    )


def downgrade() -> None:
    op.drop_column(TABLE, "viewing_id")
    op.drop_column(TABLE, "watched_said_by")
    op.drop_column(TABLE, "watched")
