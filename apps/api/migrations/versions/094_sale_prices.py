"""AS4 (MK61-02, #452): the price of each disc on a shop's sale pages, once a night.

One table, additive, nothing backfilled: it starts empty and the nightly sale check fills it.

- One row a night per sale address (``uq_sale_price_night``): what the disc sold at there when the
  check first read it that day. It is what lets Deals say "£22 there on 26 Dec" instead of taking
  the shop's own "was" price for it.
- ``same_price_since`` is carried from row to row while the price holds, so rows older than 28
  days can go without losing how long a price has stood.
- ``offer`` is the listing's own multibuy, in the page's words ("3 for £45"), when it names one.

Nothing here is a credential. Granted to both roles, guarded for CI's database, which has neither
(#268). The downgrade drops it: a shop's prices are read again the next night, and only the last
28 nights are ever kept.

Revision ID: 094
Revises: 093
Create Date: 2026-12-27

DDL is frozen here: this migration imports no application model.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "094"
down_revision: str | None = "093"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLE = "sale_prices"


def upgrade() -> None:
    op.create_table(
        TABLE,
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("retailer_id", UUID(as_uuid=True), nullable=False),
        sa.Column("address", sa.Text(), nullable=False),
        sa.Column("seen_on", sa.Date(), nullable=False),
        sa.Column("price", sa.Numeric(8, 2), nullable=False),
        sa.Column("same_price_since", sa.Date(), nullable=False),
        sa.Column("offer", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["retailer_id"], ["retailers.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("retailer_id", "address", "seen_on", name="uq_sale_price_night"),
        sa.CheckConstraint("same_price_since <= seen_on", name="ck_sale_price_since"),
    )
    for role in ("mcu_readonly", "mcu_backup"):
        op.execute(
            f"DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='{role}') THEN "
            f"GRANT SELECT ON {TABLE} TO {role}; END IF; END $$"
        )


def downgrade() -> None:
    op.drop_table(TABLE)
