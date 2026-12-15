"""AJ3 (#411): one-time setup links, and signing a person out everywhere.

``setup_links`` holds the house standard's single-use activation link. A link is 256 random
bits that the person receives once; only its SHA-256 digest is stored, so a database read
cannot sign anyone in. It is used once and expires after 48 hours, and a person has one live
link at most: a partial unique index holds it, so a new link revokes the last one first.
**The table is a credential:** granted to neither ``mcu_readonly`` nor ``mcu_backup``, and
listed in ``CREDENTIAL_TABLES`` (``services/backup.py``), so the weekly copy stops if either
role can read it.

``profiles.session_version``: every access token carries the version it was issued under, and
a token from an older one is refused. Pausing a person or resetting their PIN raises it, which
signs them out on every device at their next request rather than when a 24-hour token runs
out. A token issued before this migration carries no version and counts as 0, the column's
default, so nobody is signed out by it. Granted to both roles, guarded, as ``profiles`` is
granted column by column (050, 053, 085): a counter, no credential.

Revision ID: 086
Revises: 085
Create Date: 2026-12-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "086"
down_revision: str | None = "085"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_GRANTS = """
DO $$ BEGIN
    IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'mcu_readonly') THEN
        GRANT SELECT (session_version) ON profiles TO mcu_readonly;
    END IF;
    IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'mcu_backup') THEN
        GRANT SELECT (session_version) ON profiles TO mcu_backup;
    END IF;
END $$
"""


def upgrade() -> None:
    op.add_column(
        "profiles",
        sa.Column("session_version", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_table(
        "setup_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("profile_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column(
            "created_at_utc",
            sa.DateTime(timezone=False),
            nullable=False,
            server_default=sa.text("timezone('utc', now())"),
        ),
        sa.Column("expires_at_utc", sa.DateTime(timezone=False), nullable=False),
        sa.Column("used_at_utc", sa.DateTime(timezone=False), nullable=True),
        sa.Column("revoked_at_utc", sa.DateTime(timezone=False), nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(["profile_id"], ["profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by"], ["profiles.id"], ondelete="SET NULL"),
        sa.UniqueConstraint("token_hash", name="uq_setup_links_token_hash"),
    )
    op.create_index("ix_setup_links_profile_id", "setup_links", ["profile_id"])
    op.create_index(
        "uq_setup_links_one_live_per_person",
        "setup_links",
        ["profile_id"],
        unique=True,
        postgresql_where=sa.text("used_at_utc IS NULL AND revoked_at_utc IS NULL"),
    )
    op.execute(_GRANTS)


def downgrade() -> None:
    op.drop_index("uq_setup_links_one_live_per_person", table_name="setup_links")
    op.drop_index("ix_setup_links_profile_id", table_name="setup_links")
    op.drop_table("setup_links")
    op.drop_column("profiles", "session_version")
