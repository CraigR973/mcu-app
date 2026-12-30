"""A list per movie night, and watchlists (AU2, DECISIONS.md #475).

Adds `watchlists` and `watchlist_members`, and puts every list film on one night's list or one
watchlist. The films on the shared list (#474) become a watchlist for everybody who has upvoted
one of them: nothing is dropped, and no upvote changes.
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "096"
down_revision: str | None = "095"
branch_labels = None
depends_on = None

UTC_NOW = sa.text("timezone('utc', now())")
NAME = "Movie night ideas"
INDEXES = [
    (f"uq_movie_list_films_{place}_{column[:-3]}", place, column)
    for place in ("night", "watchlist")
    for column in ("movie_id", "tmdb_id")
]

#: Its maker chooses who is on it: whoever started the latest night, if they have upvoted a film
#: on the list, else the first admin who has, else the first voter.
MOVE_THE_LIST = f"""
DO $$
DECLARE made uuid := gen_random_uuid(); maker uuid;
BEGIN
    IF NOT EXISTS (SELECT FROM movie_list_films) THEN RETURN; END IF;
    SELECT p.id INTO maker
    FROM profiles p
    WHERE EXISTS (SELECT FROM movie_list_votes v WHERE v.user_id = p.id)
    ORDER BY
        (p.id = (SELECT created_by FROM movie_night_sessions
                 ORDER BY created_at DESC LIMIT 1)) IS TRUE DESC,
        (p.role = 'admin') DESC,
        p.id
    LIMIT 1;
    INSERT INTO watchlists (id, name, created_by) VALUES (made, '{NAME}', maker);
    INSERT INTO watchlist_members (id, watchlist_id, user_id)
    SELECT gen_random_uuid(), made, voter.user_id
    FROM (SELECT DISTINCT user_id FROM movie_list_votes) voter;
    UPDATE movie_list_films SET watchlist_id = made;
END $$
"""


def upgrade() -> None:
    op.create_table(
        "watchlists",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column(
            "created_by", UUID(as_uuid=True), sa.ForeignKey("profiles.id", ondelete="SET NULL")
        ),
        sa.Column("created_at_utc", sa.DateTime(), nullable=False, server_default=UTC_NOW),
        sa.Column("deleted_at", sa.DateTime()),
    )
    op.create_table(
        "watchlist_members",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "watchlist_id",
            UUID(as_uuid=True),
            sa.ForeignKey("watchlists.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.UniqueConstraint("watchlist_id", "user_id", name="uq_watchlist_member"),
    )
    op.add_column(
        "movie_list_films",
        sa.Column(
            "night_id",
            UUID(as_uuid=True),
            sa.ForeignKey("movie_night_sessions.id", ondelete="CASCADE"),
        ),
    )
    op.add_column(
        "movie_list_films",
        sa.Column(
            "watchlist_id",
            UUID(as_uuid=True),
            sa.ForeignKey("watchlists.id", ondelete="CASCADE"),
        ),
    )
    op.drop_index("uq_movie_list_films_movie", "movie_list_films")
    op.drop_index("uq_movie_list_films_tmdb", "movie_list_films")
    op.execute(MOVE_THE_LIST)
    op.create_check_constraint(
        "ck_movie_list_films_list", "movie_list_films", "num_nonnulls(night_id, watchlist_id) = 1"
    )
    for name, place, column in INDEXES:
        op.create_index(
            name,
            "movie_list_films",
            [f"{place}_id", column],
            unique=True,
            postgresql_where=sa.text(f"{place}_id IS NOT NULL AND {column} IS NOT NULL"),
        )
    for role in ("mcu_readonly", "mcu_backup"):
        for table in ("watchlists", "watchlist_members"):
            op.execute(
                f"DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname = '{role}') THEN "
                f"GRANT SELECT ON {table} TO {role}; END IF; END $$"
            )


def downgrade() -> None:
    for name, _, _ in INDEXES:
        op.drop_index(name, "movie_list_films")
    op.drop_constraint("ck_movie_list_films_list", "movie_list_films")
    # One card a film again: the oldest stays.
    for column in ("movie_id", "tmdb_id"):
        op.execute(
            f"DELETE FROM movie_list_films f USING movie_list_films o "
            f"WHERE f.{column} = o.{column} "
            f"AND (o.created_at_utc, o.id) < (f.created_at_utc, f.id)"
        )
    op.drop_column("movie_list_films", "watchlist_id")
    op.drop_column("movie_list_films", "night_id")
    for column in ("movie_id", "tmdb_id"):
        op.create_index(
            f"uq_movie_list_films_{column[:-3]}",
            "movie_list_films",
            [column],
            unique=True,
            postgresql_where=sa.text(f"{column} IS NOT NULL"),
        )
    op.drop_table("watchlist_members")
    op.drop_table("watchlists")
