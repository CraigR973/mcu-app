"""AN2 (#430): after a cinema trip, whether each person going watched the film, and who said so.

One table, additive, nothing backfilled, so every trip reads as it did (nobody has said).

- One row per person somebody has answered for: ``watched`` is the answer, ``said_by`` whoever gave
  it (themselves, or whoever answered for everyone going), so that person can take it back.
- ``viewing_id`` is the diary entry the answer wrote, null when it wrote none (they did not watch
  it, or their diary already had it that day), so Undo removes exactly that viewing.
- No row is "nobody has said", so Undo deletes the rows its answer wrote.

Nothing here is a credential. Granted to both roles, guarded for CI's database, which has neither
(#268). The downgrade refuses while an answer exists, as 089's does.

Revision ID: 090
Revises: 089
Create Date: 2026-12-22

DDL is frozen here: this migration imports no application model, and writes the clock default
out rather than importing it.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "090"
down_revision: str | None = "089"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLE = "cinema_trip_watches"
#: ``src.models.base.UTC_NOW`` as it stands on 22 Dec.
_UTC_NOW = sa.text("timezone('utc', now())")


def upgrade() -> None:
    op.create_table(
        TABLE,
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("trip_id", UUID(as_uuid=True), nullable=False),
        sa.Column("profile_id", UUID(as_uuid=True), nullable=False),
        sa.Column("watched", sa.Boolean(), nullable=False),
        sa.Column("said_by", UUID(as_uuid=True), nullable=True),
        sa.Column("viewing_id", UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=False), nullable=False, server_default=_UTC_NOW
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=False), nullable=False, server_default=_UTC_NOW
        ),
        sa.ForeignKeyConstraint(["trip_id"], ["cinema_trips.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["profile_id"], ["profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["said_by"], ["profiles.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["viewing_id"], ["watch_log.id"], ondelete="SET NULL"),
        sa.UniqueConstraint("trip_id", "profile_id", name="uq_cinema_trip_watch"),
    )
    op.create_index("ix_cinema_trip_watches_profile", TABLE, ["profile_id"])
    op.execute(
        f"CREATE TRIGGER {TABLE}_set_updated_at BEFORE UPDATE ON {TABLE} "
        "FOR EACH ROW EXECUTE FUNCTION set_updated_at();"
    )
    for role in ("mcu_readonly", "mcu_backup"):
        op.execute(
            f"DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='{role}') THEN "
            f"GRANT SELECT ON {TABLE} TO {role}; END IF; END $$"
        )


def downgrade() -> None:
    op.execute(
        f"DO $$ BEGIN IF EXISTS (SELECT FROM {TABLE}) THEN "
        "RAISE EXCEPTION 'Cinema trip answers exist; downgrade 090 requires owner review'; "
        "END IF; END $$"
    )
    op.execute(f"DROP TRIGGER IF EXISTS {TABLE}_set_updated_at ON {TABLE};")
    op.drop_table(TABLE)
