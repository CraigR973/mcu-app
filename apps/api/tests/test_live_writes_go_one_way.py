"""AS11 (DS57-04): a new hand-run live write goes through the one audited way.

``src/services/live_write.py`` refuses, hashes and audits; that is worth nothing if the next
batch writes a script beside it. So every module that can be run as a command and **opens the
database** must be one this file knows: a scheduled job (read from where the schedules live), the
wrapper, or a name below. A new one fails here, and belongs in ``src/live_steps`` instead.

Opening the database is the test, not writing to it: a write can sit in any service a script
calls, and reading the source for one would miss it. A new script that only reads is a line in
:data:`READS_ONLY`, which a reviewer sees.

**What this cannot see:** code typed into a shell or the SQL editor rather than committed; a
route called by hand; a scheduled job run early (#442, #443); and what a script named below is
changed to do later. Those are the procedure's to stop (``docs/agent-commands/live-write.md``).
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from tests.test_every_scheduled_thing_watched import API, REPO, railway_crons

SRC = API / "src"
WRAPPER = "live_write"

#: Ran once, at the owner's word, before the wrapper existed. History: never run again.
FINISHED = frozenset(
    {
        "deal_pushes_owner_step",
        "fill_editions",
        "fill_keywords",
        "identify_films",
        "identify_series",
        "import_collection",
        "prune_spec_results",
        "recheck_identifications",
        "remove_leftover_films",
        "repoint_watches",
        "seed_diary_questions",
        "settle_diary_questions",
        "settle_doubts",
        "settle_spec_queue",
    }
)

#: Older commands still in use, each with checks of its own: a PIN set by hand, a member's
#: diary (a hash and the runbook's undo), the cinemas' reviewed imports, and two refreshes that
#: run the app's own code. A refresh whose rows the owner approves is a step, not one of these.
STANDING = frozenset(
    {
        "import_watch_history",
        "refresh_calendar",
        "refresh_cinemas",
        "refresh_completion_sets",
        "set_pin",
    }
)

#: Reads the live database, or writes only to a throwaway one.
READS_ONLY = frozenset({"assistant_canary", "find_series_as_films"})

#: The weekly copy: its schedule is a workflow, and the one row it writes is its heartbeat.
WORKFLOW_JOBS = frozenset({"backup"})

DRIVERS = frozenset({"asyncpg", "psycopg", "psycopg2", "sqlite3"})
OPENERS = frozenset(
    {"AsyncSessionLocal", "create_async_engine", "create_engine", "engine", "get_db"}
)


def opens_the_database(source: str) -> bool:
    """It imports a database driver, or something that makes a connection."""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import) and any(
            alias.name.split(".")[0] in DRIVERS or alias.name == "src.database"
            for alias in node.names
        ):
            return True
        if isinstance(node, ast.ImportFrom) and node.module is not None:
            if node.module.split(".")[0] in DRIVERS:
                return True
            if node.module.split(".")[0] in {"sqlalchemy", "src"} and OPENERS & {
                alias.name for alias in node.names
            }:
                return True
            if node.module == "src" and "database" in {alias.name for alias in node.names}:
                return True
    return False


def commands() -> dict[str, Path]:
    """Every module that can be run: all of ``src/scripts``, and any other with a main."""
    found = {path.stem: path for path in (SRC / "scripts").glob("*.py") if path.stem != "__init__"}
    others = [*SRC.rglob("*.py"), *(REPO / "scripts").rglob("*.py")]
    for path in others:
        if path.parent != SRC / "scripts" and "__main__" in path.read_text():
            found[str(path.relative_to(REPO))] = path
    return found


def known() -> frozenset[str]:
    scheduled = {module.rsplit(".", 1)[-1] for module in railway_crons().values()}
    return FINISHED | STANDING | READS_ONLY | WORKFLOW_JOBS | scheduled | {WRAPPER}


def test_every_command_that_opens_the_database_is_known() -> None:
    opening = {name for name, path in commands().items() if opens_the_database(path.read_text())}
    assert sorted(opening - known()) == [], (
        "These commands open the database and nothing here knows them. A live write run by hand "
        "is a step in src/live_steps, run by src.scripts.live_write "
        "(docs/agent-commands/live-write.md); a script that only reads is named in READS_ONLY."
    )
    assert sorted(known() - opening) == [], "named here, but gone or no longer opening it"


def test_a_step_never_opens_the_database_itself() -> None:
    """A step's own connection would commit outside the wrapper's transaction and its refusals."""
    steps = [path for path in (SRC / "live_steps").glob("*.py")]
    assert steps, "src/live_steps has gone"
    assert [path.name for path in steps if opens_the_database(path.read_text())] == []


@pytest.mark.parametrize(
    "source",
    [
        "from src.database import AsyncSessionLocal",
        "from src.database import engine as live",
        "from src import database",
        "import src.database",
        "from sqlalchemy.ext.asyncio import create_async_engine",
        "from sqlalchemy import create_engine",
        "import psycopg2",
        "import psycopg2.extras",
        "from asyncpg import connect",
        "def run():\n    from src.database import AsyncSessionLocal",
    ],
)
def test_the_guard_sees_each_way_in(source: str) -> None:
    assert opens_the_database(source)


def test_the_guard_leaves_a_script_that_opens_nothing() -> None:
    assert not opens_the_database("from sqlalchemy.ext.asyncio import AsyncSession\nimport json")
