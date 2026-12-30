"""A copied night brings its films, not its upvotes (AU3, DECISIONS.md #476).

`carried_over` marks a card that came with a copied night, which stays on the list with nobody's
upvote on it. Every card already there is left as it was.
"""

import sqlalchemy as sa
from alembic import op

revision: str = "097"
down_revision: str | None = "096"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "movie_list_films",
        sa.Column("carried_over", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("movie_list_films", "carried_over")
