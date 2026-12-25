"""AS5 (UX62-05): when a Letterboxd sync of a person's username last read no diary entries.

- ``profiles.letterboxd_read_nothing_utc``: nullable, naive UTC, no default. Set by a sync that
  reads no entries, cleared by one that reads any and when the username changes. Nothing is
  backfilled: the weekly sync sets it for anyone whose diary still reads empty.

Not a credential. ``profiles`` is granted by column (its PIN hash is withheld), so the new column
is granted to both roles by name, guarded for CI's database, which has neither, as 092's column
is. The downgrade drops it: the fact is re-read by the next sync.

Revision ID: 093
Revises: 092
Create Date: 2026-12-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "093"
down_revision: str | None = "092"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "profiles",
        sa.Column("letterboxd_read_nothing_utc", sa.DateTime(timezone=False), nullable=True),
    )
    op.execute(
        "DO $$ BEGIN "
        "IF EXISTS (SELECT FROM pg_roles WHERE rolname='mcu_readonly') THEN "
        "GRANT SELECT (letterboxd_read_nothing_utc) ON profiles TO mcu_readonly; END IF; "
        "IF EXISTS (SELECT FROM pg_roles WHERE rolname='mcu_backup') THEN "
        "GRANT SELECT (letterboxd_read_nothing_utc) ON profiles TO mcu_backup; END IF; "
        "END $$"
    )


def downgrade() -> None:
    op.drop_column("profiles", "letterboxd_read_nothing_utc")
