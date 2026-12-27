"""A live write run by hand goes through here — Batch AS11 (DS57-04, `DECISIONS.md` #461).

Five live writes were run by hand on 23 and 24 Dec, each at the owner's word and a dry run's
counts. Two left an audit row. The safeguards were habits of whoever ran them, not a tool.

**A batch hands this module a step** (:class:`Step`): its name, what it does in a sentence, how
to read the rows it would change, and how to write them. This module owns the rest, so a new
step changes nothing here:

- :func:`plan` is the dry run. Postgres itself holds it read-only. It reads the step's rows and
  what each would become, and gives them one hash.
- :func:`apply` is the live write, in one transaction. It reads the plan again and **refuses**,
  having written nothing, unless the plan has the hash and the row count the owner approved, he
  has said so in words, the last backup is recent or a snapshot of these very rows is given, and
  the same plan was not applied before. Then it writes, reads back that it wrote the plan and
  nothing else, adds one audit row, and commits once.

``src/scripts/live_write.py`` is the command and ``docs/agent-commands/live-write.md`` the
procedure.

**What the hash covers:** the step's name and, for every row, its table, key, and each changed
column's value before and after, in an order of their own. The moment of writing cannot be known
in a dry run, so a value that is the time of the run reads :data:`AT_APPLY`; a new row's random
id is left out the same way. Titles shown to a reader are not in it. Nothing in it depends on
the machine, so a read-only dry run elsewhere and one in the live container agree.

**How the write is checked.** The transaction is REPEATABLE READ, so a planned row that anyone
else changed since it was read stops the write (Postgres refuses the lock). Afterwards every
table the transaction touched is asked which rows it wrote (their ``xmin``): one the plan does
not name, or a planned row that does not read as planned, rolls everything back. ``Step.also``
names the tables a trigger or the app writes as a consequence.
"""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from collections import Counter, defaultdict
from collections.abc import Awaitable, Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from sqlalchemy import (
    UUID,
    ColumnElement,
    Date,
    DateTime,
    Numeric,
    Table,
    Time,
    delete,
    func,
    insert,
    null,
    select,
    text,
    tuple_,
    update,
)
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, AsyncSession
from sqlalchemy.orm import Session, object_mapper
from sqlalchemy.orm.attributes import get_history

import src.models  # noqa: F401  (every table registers itself on the metadata)
from src.clock import utcnow
from src.models.admin_action import AdminAction
from src.models.base import Base
from src.models.health import JobHeartbeat
from src.models.profile import Profile, UserRole, present
from src.services import heartbeat
from src.services.audit import record_action
from src.services.backup import CREDENTIAL_COLUMNS, CREDENTIAL_TABLES

#: How old the last good backup may be. A backup by hand takes two minutes, so a day is easy to
#: meet, and at most one night's jobs have written since: what a restore would lose is small and
#: known. The weekly copy alone would let a write run six days after it.
BACKUP_MAX_AGE = timedelta(hours=24)

#: The audit rows' ``target_table``: no table of that name, so one filter lists every live write,
#: and Recent activity, which shows members ``collection_items`` rows, shows them none.
LIVE_WRITES = "live_writes"
AUDIT_LOG = "admin_actions"

#: What a value that is the moment of writing reads as, in a plan and its hash.
AT_APPLY = "(when applied)"
#: How far the database's clock and this machine's may differ when a value is judged to be it.
CLOCK_SLACK = timedelta(minutes=1)

#: One live write at a time, the whole database over (an advisory lock's key).
LOCK_KEY = 5_704_461

SNAPSHOT_FORMAT = 1
NAME = re.compile(r"[a-z0-9][a-z0-9-]{2,79}")

#: Postgres's codes for "somebody else has these rows": serialization, deadlock, lock timeout.
_CONTENDED = frozenset({"40001", "40P01", "55P03"})
#: And for "this connection may not write": a read-only transaction, no privilege.
_READ_ONLY = frozenset({"25006", "42501"})


class Refused(Exception):
    """The live write did not happen, for the reason given. Nothing was written."""


class Unsure(Exception):
    """The connection failed at the commit, so whether it was written is not known."""


def _sqlstate(failed: DBAPIError) -> str | None:
    return getattr(failed.orig, "sqlstate", None)


# ---------------------------------------------------------------------------
# What a step is
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Change:
    """One row a step would change: the columns it sets, or ``None`` to delete the row.

    ``key`` is the primary key's value, or ``{column: value}`` when the key has several. A row
    that does not exist yet is created with ``to``. ``label`` is for the person reading the dry
    run (a film's title); it is in neither the hash nor the audit row.
    """

    table: str
    key: Any
    to: Mapping[str, Any] | None
    label: str = ""


@dataclass(frozen=True)
class Run:
    """What a step is told: the moment it runs, to stamp rows with, and the admin's profile."""

    now: datetime
    admin: uuid.UUID


Read = Callable[[AsyncSession, Run], Awaitable[Sequence[Change]]]
Act = Callable[[AsyncSession, Run], Awaitable[object]]


@dataclass(frozen=True)
class Step:
    """A live write a batch hands over. See ``docs/agent-commands/live-write.md``.

    ``read`` says which rows would change and to what, writing nothing (Postgres refuses it if
    it tries). ``write`` makes the change, through the app's own code; it may commit, which
    releases only a savepoint. Left out, the planned values are written as they stand. ``also``
    names each table written as a consequence, and why: a trigger's derived fields, say. The
    step's own per-row audit entries need no mention.
    """

    name: str
    what: str
    read: Read
    write: Act | None = None
    also: Mapping[str, str] = field(default_factory=dict)

    @classmethod
    def through_the_app(
        cls, name: str, what: str, act: Act, also: Mapping[str, str] | None = None
    ) -> Step:
        """A step that is a call of the app's own code, given once.

        The dry run calls it on a session that sends no change to the database, and reads what
        it would have sent. That sees changes to loaded rows, which is how the app writes nearly
        everything; code that sends its own UPDATE or DELETE is refused by Postgres in the dry
        run, and needs a ``read`` of its own.
        """

        async def read(db: AsyncSession, run: Run) -> Sequence[Change]:
            await act(db, run)
            return pending_changes(db)

        return cls(name, what, read, act, also or {})


# ---------------------------------------------------------------------------
# Values, as the hash and the snapshot hold them
# ---------------------------------------------------------------------------


def plain(value: Any, run: Run | None = None) -> Any:
    """``value`` as JSON, the same from any driver or machine; the time of ``run`` as such."""
    if isinstance(value, Enum):
        return plain(value.value, run)
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            value = value.astimezone(UTC).replace(tzinfo=None)
        return AT_APPLY if _is_now(value, run) else value.isoformat()
    if isinstance(value, str):
        return AT_APPLY if run is not None and _is_now(_moment(value), run) else value
    if value is None or isinstance(value, bool | int | float):
        return value
    if isinstance(value, Decimal):
        return format(value.normalize(), "f")
    if isinstance(value, date | time):
        return value.isoformat()
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, Mapping):
        return {str(key): plain(inner, run) for key, inner in value.items()}
    if isinstance(value, list | tuple):
        return [plain(inner, run) for inner in value]
    raise Refused(f"A {type(value).__name__} value cannot be kept in a plan.")


def _moment(value: str) -> datetime | None:
    """A string that is an ISO date and time, as the app keeps one inside JSON."""
    if not 19 <= len(value) <= 40 or value[10:11] != "T":
        return None
    try:
        found = datetime.fromisoformat(value)
    except ValueError:
        return None
    return found if found.tzinfo is None else found.astimezone(UTC).replace(tzinfo=None)


def _is_now(value: datetime | None, run: Run | None) -> bool:
    return (
        value is not None
        and run is not None
        and run.now - CLOCK_SLACK <= value <= utcnow() + CLOCK_SLACK
    )


# ---------------------------------------------------------------------------
# The plan
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Row:
    """One planned row: what it holds now, and what it will, in the columns that change."""

    table: str
    key: tuple[Any, ...]
    before: dict[str, Any] | None
    after: dict[str, Any] | None
    #: The values to write, as the step gave them.
    values: Mapping[str, Any] | None = None
    #: Every readable column as it stands, to see that no other one moves.
    whole: Mapping[str, Any] | None = None
    label: str = ""

    @property
    def kind(self) -> str:
        if self.after is None:
            return "deleted"
        return "added" if self.before is None else "changed"

    @property
    def is_new_id(self) -> bool:
        """A new row whose id is random (uuid4), so it differs from one run to the next."""
        return self.before is None and any(
            isinstance(part, uuid.UUID) and part.version == 4 for part in self.key
        )

    def saved(self) -> dict[str, Any]:
        return {
            "table": self.table,
            "key": None if self.is_new_id else [plain(part) for part in self.key],
            "before": self.before,
            "after": self.after,
        }


@dataclass(frozen=True)
class Backup:
    """The last backup as its heartbeat tells it, judged by the database's own clock."""

    run: str
    age: timedelta | None
    #: Why it does not cover a live write, or ``None`` when it does.
    problem: str | None


@dataclass(frozen=True)
class Plan:
    step: Step
    rows: tuple[Row, ...]
    backup: Backup

    @property
    def hash(self) -> str:
        return _digest(self.step.name, [row.saved() for row in self.rows])

    def counts(self) -> list[str]:
        """``["collection items: 31 changed"]``: one entry a table, for a person to read."""
        found: dict[str, Counter[str]] = defaultdict(Counter)
        for row in self.rows:
            found[row.table][row.kind] += 1
        return [
            f"{table.replace('_', ' ')}: "
            + ", ".join(f"{found[table][kind]} {kind}" for kind in sorted(found[table]))
            for table in sorted(found)
        ]

    def snapshot(self) -> bytes:
        """The file the dry run saves: every planned row as it stood. The same plan gives the
        same bytes anywhere, so the copy kept on the Mac is the one an apply names."""
        body = {
            "format": SNAPSHOT_FORMAT,
            "step": self.step.name,
            "what": self.step.what,
            "also": dict(self.step.also),
            "hash": self.hash,
            "rows": [{**row.saved(), "label": row.label} for row in self.rows],
        }
        return (json.dumps(body, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode()


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _digest(step: str, saved: Iterable[Mapping[str, Any]]) -> str:
    rows = sorted(_canonical({k: row[k] for k in _HASHED}) for row in saved)
    return hashlib.sha256(_canonical({"step": step, "rows": rows}).encode()).hexdigest()


_HASHED = ("table", "key", "before", "after")


def _table(name: str) -> Table:
    table = Base.metadata.tables.get(name)
    if table is None:
        raise Refused(f"The step names a table that does not exist: {name}.")
    return table


def _readable(table: Table) -> list[ColumnElement[Any]]:
    """The columns a plan may hold: no credential, and not the search index Postgres keeps."""
    secret = CREDENTIAL_COLUMNS.get(table.name, frozenset())
    return [c for c in table.c if c.name not in secret and not isinstance(c.type, TSVECTOR)]


def _key_of(table: Table, change: Change) -> tuple[Any, ...]:
    names = [column.name for column in table.primary_key]
    given = change.key if isinstance(change.key, Mapping) else {names[0]: change.key}
    if set(given) != set(names) or any(given[name] is None for name in names):
        raise Refused(
            f"A {table.name} row was planned without its whole key ({', '.join(names)}). A new "
            "row needs its id before it is written."
        )
    return tuple(_typed(table.c[name], given[name]) for name in names)


def _typed(column: Any, value: Any) -> Any:
    """``value`` as the column's own type, so a plan reads as the database will answer."""
    if value is None or value == AT_APPLY:
        return value
    if isinstance(column.type, UUID) and not isinstance(value, uuid.UUID):
        return uuid.UUID(str(value))
    if isinstance(column.type, Numeric) and column.type.asdecimal:
        return Decimal(str(value))
    if isinstance(value, str):
        if isinstance(column.type, DateTime):
            return datetime.fromisoformat(value)
        if isinstance(column.type, Date):
            return date.fromisoformat(value)
        if isinstance(column.type, Time):
            return time.fromisoformat(value)
    return value


def _refuse_credentials(change: Change) -> None:
    secret = CREDENTIAL_COLUMNS.get(change.table, frozenset())
    if (
        change.table in CREDENTIAL_TABLES
        or (change.table in CREDENTIAL_COLUMNS and change.to is None)
        or secret & set(change.to or {})
    ):
        raise Refused(
            f"The step writes a credential in {change.table}, which no plan or snapshot may hold."
        )


async def _stored(
    conn: AsyncConnection, name: str, keys: Sequence[tuple[Any, ...]], *, lock: bool = False
) -> dict[tuple[Any, ...], dict[str, Any]]:
    """The rows of ``name`` under ``keys``, by key: every readable column."""
    table = _table(name)
    primary = list(table.primary_key)
    found: dict[tuple[Any, ...], dict[str, Any]] = {}
    ordered = sorted(keys, key=lambda key: [str(part) for part in key])
    for start in range(0, len(ordered), 500):
        some = ordered[start : start + 500]
        query = select(*_readable(table)).where(tuple_(*primary).in_(some)).order_by(*primary)
        for row in (await conn.execute(query.with_for_update() if lock else query)).mappings():
            found[tuple(row[column.name] for column in primary)] = dict(row)
    return found


async def _planned(conn: AsyncConnection, step: Step, run: Run) -> tuple[Row, ...]:
    """What the step would change, read under a savepoint Postgres holds read-only."""
    guard = await conn.begin_nested()
    try:
        await conn.execute(text("SET TRANSACTION READ ONLY"))
        db = AsyncSession(
            bind=conn,
            sync_session_class=_NothingSent,
            join_transaction_mode="create_savepoint",
            expire_on_commit=False,
            autoflush=False,
        )
        try:
            changes = list(await step.read(db, run))
        except HTTPException as refused:
            raise Refused(f"The app refused it: {refused.detail}") from refused
        except DBAPIError as failed:
            if _sqlstate(failed) not in _READ_ONLY:
                raise
            raise Refused(
                "The step wrote, or read what this role may not, while its rows were being read. "
                "Code that sends its own UPDATE or DELETE needs a `read` beside its `write`."
            ) from failed
        finally:
            db.sync_session.expunge_all()
            await db.close()

        wanted: dict[str, list[tuple[Any, ...]]] = defaultdict(list)
        keyed: list[tuple[Change, tuple[Any, ...]]] = []
        for change in changes:
            if change.table == AUDIT_LOG:
                raise Refused("The step plans a change to the audit log, which nothing rewrites.")
            _refuse_credentials(change)
            key = _key_of(_table(change.table), change)
            if key in wanted[change.table]:
                raise Refused(f"The step plans one {change.table} row twice: {key[0]}.")
            wanted[change.table].append(key)
            keyed.append((change, key))
        stored = {name: await _stored(conn, name, keys) for name, keys in wanted.items()}
    finally:
        await guard.rollback()
    rows = [_row(change, key, stored[change.table].get(key), run) for change, key in keyed]
    return tuple(sorted(rows, key=lambda row: _canonical(row.saved())))


def _row(change: Change, key: tuple[Any, ...], whole: dict[str, Any] | None, run: Run) -> Row:
    table = _table(change.table)
    label = change.label
    if change.to is None:
        if whole is None:
            raise Refused(f"The step deletes a {change.table} row that is not there: {key[0]}.")
        before = {name: plain(value) for name, value in whole.items()}
        return Row(change.table, key, before, None, whole=whole, label=label)
    unknown = sorted(set(change.to) - {column.name for column in _readable(table)})
    if unknown:
        raise Refused(f"{change.table} has no {', '.join(unknown)} a step may set.")
    values = {name: _typed(table.c[name], value) for name, value in change.to.items()}
    after = {name: plain(value, run) for name, value in values.items()}
    if whole is None:
        return Row(change.table, key, None, after, values, label=label)
    before = {name: plain(whole[name]) for name in values}
    if before == after:
        raise Refused(
            f"A planned {change.table} row already reads as it would after ({label or key[0]}): "
            "the step should leave it out."
        )
    return Row(change.table, key, before, after, values, whole, label)


# ---------------------------------------------------------------------------
# The app's own code, run without sending anything
# ---------------------------------------------------------------------------


class _NothingSent(Session):
    """A session that keeps every change to itself: the app's code runs, nothing is sent."""

    def flush(self, objects: Sequence[Any] | None = None) -> None:
        return None

    def commit(self) -> None:
        return None

    def refresh(self, *args: Any, **kwargs: Any) -> None:
        return None


def pending_changes(db: AsyncSession) -> list[Change]:
    """What the session would send for each object made, changed or deleted on it. The audit
    entries the app adds beside them are its own, and are left out."""
    found: list[Change] = []
    for obj in [*db.new, *db.dirty, *db.deleted]:
        if isinstance(obj, AdminAction):
            continue
        mapper = object_mapper(obj)
        table = mapper.local_table
        assert isinstance(table, Table)
        loaded = {attr.columns[0].name: attr.key for attr in mapper.column_attrs}
        held = vars(obj)
        to: dict[str, Any] | None
        if obj in db.deleted:
            to = None
        elif obj in db.new:
            to = {column: held[attr] for column, attr in loaded.items() if attr in held}
        else:
            to = {
                column: held[attr]
                for column, attr in loaded.items()
                if get_history(obj, attr).has_changes()
            }
            if not to:
                continue
        key = {column.name: held.get(loaded[column.name]) for column in table.primary_key}
        label = str(held.get("title") or held.get("set_name") or held.get("name") or "")
        found.append(Change(table.name, key, to, label))
    return found


# ---------------------------------------------------------------------------
# What stands behind a write
# ---------------------------------------------------------------------------


async def last_backup(conn: AsyncConnection) -> Backup:
    """The ``backup`` heartbeat (migration 079), and whether it covers a live write now."""
    beat = (
        await conn.execute(
            select(
                JobHeartbeat.beat_utc,
                JobHeartbeat.outcome,
                JobHeartbeat.detail,
                func.timezone("utc", func.clock_timestamp()).label("now"),
            ).where(JobHeartbeat.job == heartbeat.BACKUP)
        )
    ).one_or_none()
    if beat is None:
        return Backup("?", None, "No backup has ever been recorded.")
    detail = beat.detail or {}
    run = str(detail.get("run") or "?")
    age: timedelta = beat.now - beat.beat_utc
    if beat.outcome != "ok" or detail.get("failures"):
        problem = f"The last backup (run {run}) failed."
    elif age < timedelta(0):
        problem = f"The last backup (run {run}) is dated in the future, so its age is unknown."
    elif age >= BACKUP_MAX_AGE:
        limit = int(BACKUP_MAX_AGE / timedelta(hours=1))
        problem = f"The last backup (run {run}) is {said(age)} old; the limit is {limit} hours."
    else:
        problem = None
    return Backup(run, age, problem)


def said(age: timedelta) -> str:
    """``5 h 10 min``, or ``3 days 2 h``."""
    minutes = int(age.total_seconds() // 60)
    days, hours = minutes // 1440, minutes // 60 % 24
    if days:
        return f"{days} day{'' if days == 1 else 's'} {hours} h"
    return f"{hours} h {minutes % 60} min" if hours else f"{minutes} min"


@dataclass(frozen=True)
class Snapshot:
    """A file :func:`plan` saved, read back and found whole."""

    name: str
    sha256: str
    step: str
    what: str
    also: dict[str, str]
    hash: str
    rows: list[dict[str, Any]]

    @classmethod
    def read(cls, path: Path) -> Snapshot:
        try:
            raw = path.read_bytes()
            body = json.loads(raw)
            if body["format"] != SNAPSHOT_FORMAT:
                raise Refused(f"The snapshot {path.name} is of another format.")
            found = cls(
                path.name,
                hashlib.sha256(raw).hexdigest(),
                body["step"],
                body["what"],
                body["also"],
                body["hash"],
                body["rows"],
            )
            whole = _digest(found.step, found.rows) == found.hash
        except OSError as missing:
            raise Refused(f"The snapshot {path.name} cannot be read.") from missing
        except (ValueError, KeyError, TypeError) as broken:
            raise Refused(f"The snapshot {path.name} is not one a dry run saved.") from broken
        if not whole:
            raise Refused(f"The snapshot {path.name} was changed after it was saved.")
        return found


def put_back(snapshot: Snapshot) -> Step:
    """The step that undoes a live write from its snapshot: each row as it was before it.

    It is a live write like any other, with a dry run, a word and an audit row of its own. It
    refuses when a row no longer reads as the write left it, so a later change is never lost.
    """

    async def read(db: AsyncSession, run: Run) -> Sequence[Change]:
        conn = await db.connection()
        changes = []
        moved = 0
        for saved in snapshot.rows:
            if saved["key"] is None:
                raise Refused(
                    f"{snapshot.step} added a {saved['table']} row under a new id, which the "
                    "snapshot cannot name. Take it out with a step of its own."
                )
            table = _table(saved["table"])
            names = [column.name for column in table.primary_key]
            key = dict(zip(names, saved["key"], strict=True))
            typed = _key_of(table, Change(table.name, key, None))
            now = (await _stored(conn, table.name, [typed])).get(typed)
            after = saved["after"]
            left = None if now is None else {n: plain(now[n]) for n in after or {}}
            if not _reads_as(after, left):
                moved += 1
            before = saved["before"]
            changes.append(Change(table.name, key, before, saved["label"]))
        if moved:
            raise Refused(
                f"{moved} of the {len(changes)} rows no longer read as {snapshot.step} left them, "
                "so putting them back would lose a later change."
            )
        return changes

    name = f"put-back-{snapshot.step}"
    return Step(name, f"Put back what {snapshot.step} changed", read, also=snapshot.also)


def _reads_as(planned: Any, found: Any) -> bool:
    """``found`` is what was planned, where a moment of writing is any value at all."""
    if planned == AT_APPLY:
        return found is not None
    if isinstance(planned, dict) and isinstance(found, dict):
        return planned.keys() == found.keys() and all(
            _reads_as(planned[key], found[key]) for key in planned
        )
    if isinstance(planned, list) and isinstance(found, list):
        return len(planned) == len(found) and all(map(_reads_as, planned, found))
    return bool(planned == found)


# ---------------------------------------------------------------------------
# The dry run
# ---------------------------------------------------------------------------


async def _admin(conn: AsyncConnection) -> uuid.UUID:
    """The admin, by role and never by name."""
    found = list(
        await conn.scalars(select(Profile.id).where(Profile.role == UserRole.admin, present()))
    )
    if len(found) != 1:
        raise Refused(f"The app has {len(found)} active admins, so who approved it is unclear.")
    return found[0]


def _named(step: Step) -> None:
    if not NAME.fullmatch(step.name) or not step.what.strip():
        raise Refused("A step needs a short name (a-z, 0-9 and -) and a sentence saying what.")
    for table in step.also:
        _table(table)


async def plan(engine: AsyncEngine, step: Step) -> Plan:
    """The dry run: every row the step would change, now and after. Writes nothing."""
    _named(step)
    async with engine.connect() as conn, conn.begin() as transaction:
        await conn.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
        run = Run(utcnow(), await _admin(conn))
        found = Plan(step, await _planned(conn, step, run), await last_backup(conn))
        await transaction.rollback()
    return found


# ---------------------------------------------------------------------------
# The live write
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Applied:
    plan: Plan
    audit_id: uuid.UUID
    changes: dict[str, Any]


async def apply(
    engine: AsyncEngine,
    step: Step,
    *,
    expect_hash: str,
    expect_rows: int,
    words: str,
    commit: str | None,
    snapshot: Path | None = None,
) -> Applied:
    """Write the plan the owner approved, or raise :class:`Refused` having written nothing."""
    _named(step)
    if not words.strip():
        raise Refused("The owner's own words are needed: what he said when he approved it.")
    if not commit:
        raise Refused(
            "This is not a deployed copy of the app (no commit is known). A live write runs "
            "inside the live API container."
        )
    async with engine.connect() as conn:
        transaction = await conn.begin()
        try:
            applied = await _apply(
                conn, step, expect_hash, expect_rows, words.strip(), commit, snapshot
            )
        except DBAPIError as failed:
            await transaction.rollback()
            if _sqlstate(failed) in _READ_ONLY:
                raise Refused("This connection may only read the database.") from failed
            if _sqlstate(failed) in _CONTENDED:
                raise Refused(
                    "Something else changed these rows, or is changing them, since they were "
                    "read. Run the dry run again."
                ) from failed
            raise
        except BaseException:
            await transaction.rollback()
            raise
        try:
            await transaction.commit()
        except Exception as lost:
            raise Unsure(
                "The connection failed while the write was being committed. Look for its hash on "
                "the Audit log before doing anything else."
            ) from lost
    return applied


async def _apply(
    conn: AsyncConnection,
    step: Step,
    expect_hash: str,
    expect_rows: int,
    words: str,
    commit: str,
    snapshot: Path | None,
) -> Applied:
    await conn.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
    await conn.execute(text("SET LOCAL lock_timeout = '10s'"))
    # Held until the transaction ends. Not a session's lock: the live address is a pooled one.
    if not await conn.scalar(select(func.pg_try_advisory_xact_lock(LOCK_KEY))):
        raise Refused("Another live write is running.")
    done = await conn.scalar(
        select(AdminAction.created_at).where(
            AdminAction.target_table == LIVE_WRITES,
            AdminAction.changes["plan_sha256"].astext == expect_hash,
        )
    )
    if done is not None:
        raise Refused(f"This plan was already applied, on {done:%d %b %Y at %H:%M} UTC.")

    run = Run(utcnow(), await _admin(conn))
    found = Plan(step, await _planned(conn, step, run), await last_backup(conn))
    if len(found.rows) != expect_rows:
        raise Refused(f"The plan now holds {len(found.rows)} rows, not the {expect_rows} approved.")
    if not found.rows:
        raise Refused("The plan holds no rows, so there is nothing to write.")
    if found.hash != expect_hash:
        raise Refused(
            "The plan is not the one approved: its rows or their values differ. Its hash is now "
            f"{found.hash}."
        )
    way_back, kept = _safeguard(found, snapshot)

    keys: dict[str, list[tuple[Any, ...]]] = defaultdict(list)
    for row in found.rows:
        if row.before is not None:
            keys[row.table].append(row.key)
    for name in sorted(keys):
        await _stored(conn, name, keys[name], lock=True)

    started = await _tally(conn)
    db = AsyncSession(bind=conn, join_transaction_mode="create_savepoint", expire_on_commit=False)
    try:
        if step.write is None:
            await _write(conn, found.rows, run)
        else:
            try:
                await step.write(db, run)
            except HTTPException as refused:
                raise Refused(f"The app refused it: {refused.detail}") from refused
            await db.commit()
        entries = await _check(conn, found, run, started)
        changes: dict[str, Any] = {
            "step": step.name,
            "what": step.what,
            "counts": found.counts() + ([f"audit log: {entries} by the step"] if entries else []),
            "way_back": way_back,
            "owner_said": words,
            "code_commit": commit,
            "plan_sha256": found.hash,
            **kept,
        }
        kinds = {row.kind for row in found.rows}
        entry = record_action(
            db,
            user_id=run.admin,
            action_type={"added": "create", "deleted": "delete"}.get(kinds.pop(), "update")
            if len(kinds) == 1
            else "update",
            target_table=LIVE_WRITES,
            target_id=step.name,
            changes=changes,
        )
        await db.commit()
    finally:
        await db.close()
    return Applied(found, entry.id, changes)


def _safeguard(found: Plan, snapshot: Path | None) -> tuple[str, dict[str, str]]:
    """What a mistake would be put right from, for the audit row; or a refusal."""
    if snapshot is None:
        if found.backup.problem is not None or found.backup.age is None:
            raise Refused(
                f"{found.backup.problem} Run the Backup workflow first, or give the dry run's "
                "snapshot."
            )
        return f"backup run {found.backup.run}, {said(found.backup.age)} old", {}
    held = Snapshot.read(snapshot)
    if held.step != found.step.name or held.hash != found.hash:
        raise Refused(
            f"The snapshot {held.name} is of another plan, not of the rows to be changed."
        )
    return f"snapshot {held.name}", {"snapshot_sha256": held.sha256}


def _in_order(rows: Sequence[Row]) -> list[Row]:
    """The order the app's own session writes in: a row before those that point at it, then the
    deletes the other way round. A lookup and its results put back in the plan's own order would
    put the results first, and Postgres would refuse them (AS8)."""
    depth = {table.name: place for place, table in enumerate(Base.metadata.sorted_tables)}
    kept = sorted((row for row in rows if row.values is not None), key=lambda r: depth[r.table])
    gone = sorted((row for row in rows if row.values is None), key=lambda r: -depth[r.table])
    return [*kept, *gone]


async def _write(conn: AsyncConnection, rows: Sequence[Row], run: Run) -> None:
    """The planned values as they stand, for a step with no ``write`` of its own."""
    for row in _in_order(rows):
        table = _table(row.table)
        this = tuple_(*table.primary_key) == tuple_(*row.key)
        if row.values is None:
            await conn.execute(delete(table).where(this))
            continue
        # SQL NULL, never JSON's: `None` in a JSONB column would otherwise be stored as `null`.
        values = {
            name: null() if value is None else run.now if value == AT_APPLY else value
            for name, value in row.values.items()
        }
        if row.before is None:
            key = dict(zip((c.name for c in table.primary_key), row.key, strict=True))
            await conn.execute(insert(table).values({**values, **key}))
        else:
            await conn.execute(update(table).where(this).values(values))


# ---------------------------------------------------------------------------
# That it wrote the plan, and nothing else
# ---------------------------------------------------------------------------


async def _tally(conn: AsyncConnection) -> dict[str, tuple[int, int, int]]:
    """Rows inserted, updated and deleted so far, by table. Taken before and after, because a
    pooled connection can still hold counts of the transaction before this one."""
    rows = await conn.execute(
        text(
            "SELECT relname, n_tup_ins, n_tup_upd, n_tup_del FROM pg_stat_xact_user_tables "
            "WHERE schemaname = 'public'"
        )
    )
    return {name: (int(ins), int(upd), int(gone)) for name, ins, upd, gone in rows}


async def _mine(conn: AsyncConnection, table: Table) -> dict[tuple[Any, ...], dict[str, Any]]:
    """The rows this transaction inserted or updated. Under REPEATABLE READ no other row it can
    see was written by a transaction numbered at or past its snapshot's end."""
    primary = list(table.primary_key)
    query = select(*_readable(table)).where(
        text(
            f"({table.name}.xmin::text)::bigint >= "
            "(pg_snapshot_xmax(pg_current_snapshot())::text)::bigint % 4294967296"
        )
    )
    return {
        tuple(row[column.name] for column in primary): dict(row)
        for row in (await conn.execute(query)).mappings()
    }


async def _check(
    conn: AsyncConnection, found: Plan, run: Run, started: Mapping[str, tuple[int, int, int]]
) -> int:
    """Refuse unless what was written is the plan. Returns the step's own audit entries."""
    planned: dict[str, list[Row]] = defaultdict(list)
    for row in found.rows:
        planned[row.table].append(row)
    entries = 0
    touched = {
        name: tuple(
            now - was for now, was in zip(counts, started.get(name, (0, 0, 0)), strict=True)
        )
        for name, counts in (await _tally(conn)).items()
    }
    for name in sorted({n for n, counts in touched.items() if any(counts)} | set(planned)):
        inserted, updated, deleted = touched.get(name, (0, 0, 0))
        if name == AUDIT_LOG:
            if updated or deleted:
                raise Refused("The step changed the audit log, which nothing rewrites.")
            entries = inserted
            continue
        if name not in planned:
            if name not in found.step.also:
                raise Refused(
                    f"The write touched {name}, which the plan does not name. If that is a "
                    "consequence, the step says so in `also`."
                )
            continue
        _check_table(
            name,
            planned[name],
            await _mine(conn, _table(name)),
            await _stored(conn, name, [row.key for row in planned[name] if not row.is_new_id]),
            deleted,
            run,
            name in found.step.also,
        )
    return entries


def _check_table(
    name: str,
    rows: Sequence[Row],
    mine: dict[tuple[Any, ...], dict[str, Any]],
    now: Mapping[tuple[Any, ...], dict[str, Any]],
    deleted: int,
    run: Run,
    loose: bool,
) -> None:
    """One table's rows against its plan. ``loose``: a trigger or the app also writes it."""

    def refuse(what: str) -> Refused:
        return Refused(f"The write did not match its plan: {what} in {name}.")

    new = [_canonical(row.after) for row in rows if row.is_new_id]
    for row in rows:
        if row.is_new_id:
            continue
        mine.pop(row.key, None)
        stored = now.get(row.key)
        if row.after is None:
            if stored is not None:
                raise refuse("a row planned to go is still there")
            continue
        if stored is None:
            raise refuse("a planned row is missing")
        if {column: plain(stored[column], run) for column in row.after} != row.after:
            raise refuse("a planned row reads differently")
        if row.whole is not None and not loose:
            others = set(row.whole) - set(row.after) - {"updated_at"}
            if any(plain(stored[column]) != plain(row.whole[column]) for column in others):
                raise refuse("another column of a planned row moved")
    if new:
        columns = [set(row.after or {}) for row in rows if row.is_new_id]
        for wanted, names in zip(new, columns, strict=True):
            match = next(
                (
                    key
                    for key, stored in mine.items()
                    if _canonical({column: plain(stored[column], run) for column in names})
                    == wanted
                ),
                None,
            )
            if match is None:
                raise refuse("a planned new row is missing")
            del mine[match]
    if loose:
        return
    if mine:
        raise refuse(f"{len(mine)} unplanned rows were written")
    if deleted != sum(1 for row in rows if row.after is None):
        raise refuse("rows were deleted that were not planned")
