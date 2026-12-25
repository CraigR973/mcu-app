"""AS5 (UX62-05): migration 093's guarded grants, run for real on Postgres.

The new column holds when a diary read nothing, not a credential, so both roles read it by
name; the PIN hash beside it stays withheld. Proved from the catalogue, never by selecting.
"""

import importlib.util
from pathlib import Path

from sqlalchemy import text

from tests.test_collection_write_api import api_session as api_session


def statements(monkeypatch, method):
    path = Path(__file__).parents[1] / "migrations/versions/093_letterboxd_read_nothing.py"
    spec = importlib.util.spec_from_file_location("read_nothing_migration", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sql = []

    class Operations:
        def execute(self, value):
            sql.append(str(value))

        def __getattr__(self, name):
            return lambda *args, **kwargs: None

    monkeypatch.setattr(module, "op", Operations())
    getattr(module, method)()
    return sql


async def test_both_roles_read_the_column_by_name_and_never_the_pin(api_session, monkeypatch):
    db = api_session
    guards = [s for s in statements(monkeypatch, "upgrade") if "pg_roles" in s]
    assert guards, "the grant is guarded, as CI's database has neither role"
    # Without the roles (CI's database) the guard does nothing and does not fail.
    for role in ("mcu_readonly", "mcu_backup"):
        if not await db.scalar(
            text("SELECT EXISTS (SELECT FROM pg_roles WHERE rolname=:role)"), {"role": role}
        ):
            for guard in guards:
                await db.execute(text(guard))
            # CREATE ROLE is transactional: other databases cannot see this test role.
            await db.execute(text(f"CREATE ROLE {role}"))
    for guard in guards:
        await db.execute(text(guard))
    for role in ("mcu_readonly", "mcu_backup"):
        assert await db.scalar(
            text(
                "SELECT has_column_privilege(:role,'profiles',"
                "'letterboxd_read_nothing_utc','SELECT')"
            ),
            {"role": role},
        )
        assert not await db.scalar(
            text("SELECT has_column_privilege(:role,'profiles','pin_hash','SELECT')"),
            {"role": role},
        )
