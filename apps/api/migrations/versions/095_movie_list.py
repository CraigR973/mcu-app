"""One movie list everybody shares (AT2, DECISIONS.md #474).

Adds `movie_list_films` and `movie_list_votes`, and starts the list from what people have put
forward on past nights: each such film once, with the upvote of whoever put it forward and nobody
else's (picks stay private), dated when they did, so a film they have logged since is already
spent. The ten a night dealt are credited to nobody and do not come across. Nothing is changed
or removed.
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "095"
down_revision: str | None = "094"
branch_labels = None
depends_on = None

UTC_NOW = sa.text("timezone('utc', now())")
TABLES = ("movie_list_films", "movie_list_votes")

#: Every film somebody put forward, with the one way it is named on the list: its TMDB id where it
#: is a film's, else its shelf row.
PUT_FORWARD = """
    SELECT s.id, s.suggested_by, s.title, s.year, s.poster_path, s.created_at_utc,
           COALESCE(m.id, t.id) AS movie_id,
           CASE WHEN m.media_type = 'tv' THEN NULL ELSE COALESCE(m.tmdb_id, s.tmdb_id) END
               AS tmdb_id
    FROM movie_night_suggestions s
    LEFT JOIN movies m ON m.id = s.movie_id
    LEFT JOIN LATERAL (
        SELECT id FROM movies
        WHERE s.movie_id IS NULL AND tmdb_id = s.tmdb_id AND media_type IS DISTINCT FROM 'tv'
        ORDER BY deleted_at NULLS FIRST, id LIMIT 1
    ) t ON TRUE
    WHERE s.suggested_by IS NOT NULL
"""
KEY = "COALESCE(p.tmdb_id::text, p.movie_id::text)"


def upgrade() -> None:
    op.create_table(
        "movie_list_films",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("movie_id", UUID(as_uuid=True), sa.ForeignKey("movies.id", ondelete="RESTRICT")),
        sa.Column("tmdb_id", sa.Integer()),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("year", sa.Integer()),
        sa.Column("poster_path", sa.Text()),
        sa.Column(
            "added_by", UUID(as_uuid=True), sa.ForeignKey("profiles.id", ondelete="SET NULL")
        ),
        sa.Column("created_at_utc", sa.DateTime(), nullable=False, server_default=UTC_NOW),
        sa.CheckConstraint(
            "movie_id IS NOT NULL OR tmdb_id IS NOT NULL", name="ck_movie_list_films_film"
        ),
    )
    for column in ("movie_id", "tmdb_id"):
        name = column.removesuffix("_id")
        op.create_index(
            f"uq_movie_list_films_{name}",
            "movie_list_films",
            [column],
            unique=True,
            postgresql_where=sa.text(f"{column} IS NOT NULL"),
        )
    op.create_table(
        "movie_list_votes",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "film_id",
            UUID(as_uuid=True),
            sa.ForeignKey("movie_list_films.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("voted_at_utc", sa.DateTime(), nullable=False, server_default=UTC_NOW),
        sa.UniqueConstraint("film_id", "user_id", name="uq_movie_list_vote"),
    )
    op.execute(
        f"""
        WITH p AS ({PUT_FORWARD}),
        first AS (
            SELECT DISTINCT ON ({KEY}) p.* FROM p ORDER BY {KEY}, p.created_at_utc, p.id
        )
        INSERT INTO movie_list_films
            (id, movie_id, tmdb_id, title, year, poster_path, added_by, created_at_utc)
        SELECT gen_random_uuid(), movie_id, tmdb_id, title, year, poster_path, suggested_by,
               created_at_utc
        FROM first
        ON CONFLICT DO NOTHING
        """
    )
    op.execute(
        f"""
        WITH p AS ({PUT_FORWARD})
        INSERT INTO movie_list_votes (id, film_id, user_id, voted_at_utc)
        SELECT gen_random_uuid(), f.id, p.suggested_by, max(p.created_at_utc)
        FROM p
        JOIN movie_list_films f
          ON f.tmdb_id = p.tmdb_id OR (p.tmdb_id IS NULL AND f.movie_id = p.movie_id)
        GROUP BY f.id, p.suggested_by
        """
    )
    for role in ("mcu_readonly", "mcu_backup"):
        for table in TABLES:
            op.execute(
                f"DO $$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname = '{role}') THEN "
                f"GRANT SELECT ON {table} TO {role}; END IF; END $$"
            )


def downgrade() -> None:
    op.drop_table("movie_list_votes")
    op.drop_table("movie_list_films")
