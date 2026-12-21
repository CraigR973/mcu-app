"""AN1 (#430): who on a cinema trip has a ticket, and who said so.

One table, additive, nothing backfilled, so every trip reads as it did (nobody has said).

- One row per person with a ticket, for one of the trip's times (``trip_revision``): a move asks
  again, and a ticket for the old time is kept, and shown as for that time, until taken back.
- ``said_by`` is whoever said it; ``answer_id`` groups the rows one answer wrote, so Undo removes
  exactly those. ``for_everyone`` is which of the two answers it was.
- ``starts_utc`` and ``venue_name`` are the time the ticket was for, as the trip had it then: the
  trip itself keeps only its current time.

Nothing here is a credential. Granted to both roles, guarded for CI's database, which has neither
(#268). The downgrade refuses while a ticket exists, as 072's does.

Revision ID: 089
Revises: 088
Create Date: 2026-12-21

DDL is frozen here: this migration imports no application model, and writes the clock default
out rather than importing it.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "089"
down_revision: str | None = "088"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLE = "cinema_trip_tickets"
#: ``src.models.base.UTC_NOW`` as it stands on 21 Dec.
_UTC_NOW = sa.text("timezone('utc', now())")


def upgrade() -> None:
    op.create_table(
        TABLE,
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("trip_id", UUID(as_uuid=True), nullable=False),
        sa.Column("profile_id", UUID(as_uuid=True), nullable=False),
        sa.Column("said_by", UUID(as_uuid=True), nullable=True),
        sa.Column("answer_id", UUID(as_uuid=True), nullable=False),
        sa.Column("for_everyone", sa.Boolean(), nullable=False),
        sa.Column("trip_revision", sa.Integer(), nullable=False),
        sa.Column("starts_utc", sa.DateTime(timezone=False), nullable=False),
        sa.Column("venue_name", sa.String(200), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=False), nullable=False, server_default=_UTC_NOW
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=False), nullable=False, server_default=_UTC_NOW
        ),
        sa.ForeignKeyConstraint(["trip_id"], ["cinema_trips.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["profile_id"], ["profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["said_by"], ["profiles.id"], ondelete="SET NULL"),
        sa.UniqueConstraint("trip_id", "profile_id", "trip_revision", name="uq_cinema_trip_ticket"),
        sa.CheckConstraint("trip_revision >= 1", name="ck_cinema_trip_ticket_revision"),
    )
    op.create_index("ix_cinema_trip_tickets_trip", TABLE, ["trip_id", "trip_revision"])
    op.create_index("ix_cinema_trip_tickets_answer", TABLE, ["answer_id"])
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
        "RAISE EXCEPTION 'Cinema trip tickets exist; downgrade 089 requires owner review'; "
        "END IF; END $$"
    )
    op.execute(f"DROP TRIGGER IF EXISTS {TABLE}_set_updated_at ON {TABLE};")
    op.drop_table(TABLE)
