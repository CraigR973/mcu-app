"""AJ1 (#411): a member role, and who keeps the shelves by a stored flag.

``member`` joins ``user_role``: a person who browses the shared collection and keeps their own
diary, nights and trips, but changes no discs or wants. Postgres refuses to use an enum value in
the transaction that added it, and this chain runs in one transaction, so the value is added in
an autocommit block of its own and committed before anything names it.

``profiles.keeps_shelves`` replaces #306's binding of Mark's jobs to Mark's id: the admins and
anyone with the flag keep the shelves. It is set here, once, for Mark's owner-verified id, the
one place that id lives outside the test fixtures. A database with no such profile, CI's
included, sets it for nobody. A check holds that no member keeps the shelves.

Grants: the new column to ``mcu_readonly`` and ``mcu_backup``, guarded, as ``profiles`` is
granted column by column (050, 053). It is no credential.

The downgrade refuses while any member exists, rather than promote one, then rebuilds
``user_role`` without ``member``: Postgres cannot drop an enum value.

Revision ID: 085
Revises: 084
Create Date: 2026-12-14
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "085"
down_revision: str | None = "084"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

#: Mark's profile, verified by the owner (#306). Nothing else in the app names it any more.
_MARK = "d900b8bc-a46c-4691-9c16-cde3b4d72cd5"
_CHECK = "ck_profiles_member_keeps_no_shelves"

_GRANTS = """
DO $$ BEGIN
    IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'mcu_readonly') THEN
        GRANT SELECT (keeps_shelves) ON profiles TO mcu_readonly;
    END IF;
    IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'mcu_backup') THEN
        GRANT SELECT (keeps_shelves) ON profiles TO mcu_backup;
    END IF;
END $$
"""


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'member'")
    op.add_column(
        "profiles",
        sa.Column("keeps_shelves", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.execute(f"UPDATE profiles SET keeps_shelves = true WHERE id = '{_MARK}'")
    op.create_check_constraint(_CHECK, "profiles", "role <> 'member' OR NOT keeps_shelves")
    op.execute(_GRANTS)


def downgrade() -> None:
    members = op.get_bind().scalar(
        sa.text("SELECT count(*) FROM profiles WHERE role::text = 'member'")
    )
    if members:
        raise RuntimeError(
            f"{members} profile(s) are members: this downgrade never promotes one. "
            "Remove or change them first."
        )
    op.drop_constraint(_CHECK, "profiles", type_="check")
    op.drop_column("profiles", "keeps_shelves")
    op.execute("ALTER TYPE user_role RENAME TO user_role_before_085")
    op.execute("CREATE TYPE user_role AS ENUM ('admin', 'viewer')")
    op.execute("ALTER TABLE profiles ALTER COLUMN role DROP DEFAULT")
    op.execute("ALTER TABLE profiles ALTER COLUMN role TYPE user_role USING role::text::user_role")
    op.execute("ALTER TABLE profiles ALTER COLUMN role SET DEFAULT 'viewer'")
    op.execute("DROP TYPE user_role_before_085")
