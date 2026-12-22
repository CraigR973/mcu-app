"""AO1 (#434): a film said for a night after it was over.

A night with picks that nobody settled closes by itself the morning after (`closing.py`), and the
first answer to "Did you watch it?" then says which film it was: the night's only match, by rule,
or the one somebody chose. That writes the settled columns from migration 087, and this one says
when, so that the answer, taken back, can take the film back with it. A film settled on while the
night was open is not taken back that way.

- ``movie_night_sessions.settled_late_at_utc``: when the film was said after the night closed. Null
  for every night settled while it was open, and for every night before AO1, so nothing is
  backfilled and every night reads as it did.

Not a credential. Granted to both roles by column, guarded for CI's database, which has neither,
as 087's are: ``invite_token`` on ``movie_night_sessions`` must stay unreadable. The downgrade drops
the column, which holds no answer: those are on the participants' rows (088).

Revision ID: 091
Revises: 090
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "091"
down_revision: str | None = "090"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "movie_night_sessions",
        sa.Column("settled_late_at_utc", sa.DateTime(timezone=False), nullable=True),
    )
    op.create_check_constraint(
        "ck_movie_night_sessions_settled_late",
        "movie_night_sessions",
        "settled_late_at_utc IS NULL OR settled_suggestion_id IS NOT NULL",
    )
    op.execute(
        "DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'mcu_readonly') THEN "
        "GRANT SELECT (settled_late_at_utc) ON movie_night_sessions TO mcu_readonly; END IF; "
        "IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'mcu_backup') THEN "
        "GRANT SELECT (settled_late_at_utc) ON movie_night_sessions TO mcu_backup; END IF; "
        "END $$"
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_movie_night_sessions_settled_late", "movie_night_sessions", type_="check"
    )
    op.drop_column("movie_night_sessions", "settled_late_at_utc")
