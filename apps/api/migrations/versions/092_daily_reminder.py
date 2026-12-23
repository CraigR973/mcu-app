"""AQ1 (#444): the morning push summing up a person's own Needs you, and its switch.

- ``notification_preferences.daily_reminder_enabled``: on by default (the owner's choice 2), so
  every existing person's row reads true and nothing is backfilled by hand.
- ``notifications.category`` may now be ``daily_reminder``.

Not a credential. Granted to both roles by column, guarded for CI's database, which has neither,
as 070's and 073's columns on this table are. The downgrade refuses while a ``daily_reminder``
notification exists, as 070's does for its category: those rows are the record of what was sent.

Revision ID: 092
Revises: 091
Create Date: 2026-12-23
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "092"
down_revision: str | None = "091"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_OLD = (
    "'deals','sale_events','releases','loans','movie_night','attention',"
    "'collection_additions','cinemas'"
)


def upgrade() -> None:
    op.add_column(
        "notification_preferences",
        sa.Column("daily_reminder_enabled", sa.Boolean(), nullable=False, server_default="true"),
    )
    op.drop_constraint("ck_notifications_category", "notifications", type_="check")
    op.create_check_constraint(
        "ck_notifications_category", "notifications", f"category IN ({_OLD},'daily_reminder')"
    )
    for role in ("mcu_readonly", "mcu_backup"):
        op.execute(
            f"DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='{role}') THEN "
            f"GRANT SELECT (daily_reminder_enabled) ON notification_preferences TO {role}; "
            f"END IF; END $$"
        )


def downgrade() -> None:
    op.execute(
        "DO $$ BEGIN IF EXISTS (SELECT FROM notifications "
        "WHERE category='daily_reminder') THEN "
        "RAISE EXCEPTION 'Retain daily reminder notifications; downgrade 092 requires owner "
        "review'; END IF; END $$"
    )
    op.drop_constraint("ck_notifications_category", "notifications", type_="check")
    op.create_check_constraint(
        "ck_notifications_category", "notifications", f"category IN ({_OLD})"
    )
    op.drop_column("notification_preferences", "daily_reminder_enabled")
