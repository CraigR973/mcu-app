"""Run a live write by hand, through the one audited way — AS11 (DS57-04, `DECISIONS.md` #461).

The step is a module in ``src/live_steps`` (``as8_box_labels.py`` is ``as8_box_labels`` here).
**First the dry run, which Postgres itself holds read-only:**

    DATABASE_URL=<the read-only role> PYTHONPATH=apps/api \\
      apps/api/.venv/bin/python3.12 -m src.scripts.live_write plan <step> --out <file>

It prints the counts, the rows and the plan's hash, and saves every row as it stands to
``--out``: that file is the snapshot, and the way back. **Then, at the owner's word on those
counts and that hash, inside the live API container:**

    python -m src.scripts.live_write apply <step> --rows N --hash H --words "<the owner's words>"

It refuses, writing nothing and exiting 3, unless the plan read again has that hash and count,
and the last backup is under 24 hours old. ``--snapshot <file>`` stands in for the backup. One
row on the Audit log records it. ``--put-back <file>`` in place of the step plans, then applies,
the undoing of an earlier write from its snapshot.

The procedure is ``docs/agent-commands/live-write.md``.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib
import os
import re
import sys
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from src.config import settings
from src.services import live_write as service

REFUSED = 3
UNSURE = 4
#: How many rows the dry run prints; the file has them all.
SHOWN = 40


def find_step(name: str) -> service.Step:
    """The step ``src/live_steps/<name>.py`` defines."""
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
        raise service.Refused(f"{name} is not the name of a module in src/live_steps.")
    module = f"src.live_steps.{name}"
    try:
        step = importlib.import_module(module).STEP
    except ModuleNotFoundError as missing:
        if missing.name != module:
            raise
        raise service.Refused(f"There is no step called {name} in src/live_steps.") from missing
    except AttributeError as missing:
        raise service.Refused(f"src/live_steps/{name}.py defines no STEP.") from missing
    if not isinstance(step, service.Step):
        raise service.Refused(f"src/live_steps/{name}.py's STEP is not a live-write step.")
    return step


def save(path: Path, content: bytes) -> None:
    """Write the snapshot, readable by its owner alone. One already there is never overwritten:
    it may be the only record of how some rows stood."""
    if path.exists():
        if path.read_bytes() != content:
            raise service.Refused(f"{path} already holds another snapshot. Give a new name.")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as out:
        out.write(content)


def _value(value: Any) -> str:
    said = "nothing" if value is None else str(value)
    return said if len(said) <= 60 else said[:57] + "..."


def describe(row: service.Row) -> str:
    name = row.label or ("new" if row.is_new_id else " ".join(str(part) for part in row.key))
    head = f"  {row.table.replace('_', ' ')} · {name}"
    if row.after is None:
        return f"{head}: deleted"
    if row.before is None:
        return f"{head}: added"
    moves = (f"{c}: {_value(row.before[c])} -> {_value(row.after[c])}" for c in sorted(row.after))
    return f"{head}: {'; '.join(moves)}"


async def run_plan(engine: AsyncEngine, step: service.Step, how: str, out: Path) -> int:
    found = await service.plan(engine, step)
    content = found.snapshot()
    save(out, content)
    print(f"{step.name}: {step.what}")
    for line in found.counts():
        print(f"  {line}")
    for table, why in sorted(step.also.items()):
        print(f"  {table.replace('_', ' ')}: also written, {why}")
    print("\nThe rows:")
    for row in found.rows[:SHOWN]:
        print(describe(row))
    if len(found.rows) > SHOWN:
        print(f"  and {len(found.rows) - SHOWN} more, in the file")
    backup = found.backup
    if backup.problem is None and backup.age is not None:
        print(f"\nBackup: run {backup.run}, {service.said(backup.age)} old. Recent enough.")
    else:
        print(f"\nBackup: {backup.problem}")
    print(f"Snapshot: {out}, SHA-256 {hashlib.sha256(content).hexdigest()}")
    print(f"Hash: {found.hash}")
    print("Nothing was written. At the owner's word on these counts and this hash:")
    print(
        f"  python -m src.scripts.live_write apply {how} --rows {len(found.rows)} "
        f'--hash {found.hash} --words "<what the owner said>"'
    )
    return 0


async def run_apply(engine: AsyncEngine, step: service.Step, args: argparse.Namespace) -> int:
    done = await service.apply(
        engine,
        step,
        expect_hash=args.hash,
        expect_rows=args.rows,
        words=args.words,
        commit=settings.railway_git_commit_sha,
        snapshot=args.snapshot,
    )
    print(f"Written and committed: {step.name}.")
    for line in done.changes["counts"]:
        print(f"  {line}")
    print(f"  way back: {done.changes['way_back']}")
    print(f"Audit log entry {done.audit_id}, hash {done.plan.hash}")
    return 0


async def run(args: argparse.Namespace) -> int:
    # Said outright, never defaulted: the settings would otherwise read an `.env` file, and the
    # Mac's hold the live owner's address.
    if not os.environ.get("DATABASE_URL"):
        raise service.Refused("DATABASE_URL is not set.")
    if (args.step is None) == (args.put_back is None):
        raise service.Refused("Give a step's name, or --put-back and a snapshot.")
    if args.put_back is not None:
        step = service.put_back(service.Snapshot.read(args.put_back))
        how = f"--put-back {args.put_back}"
    else:
        step, how = find_step(args.step), args.step
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    try:
        if args.command == "plan":
            return await run_plan(engine, step, how, args.out)
        return await run_apply(engine, step, args)
    finally:
        await engine.dispose()


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    commands = top.add_subparsers(dest="command", required=True)
    dry = commands.add_parser("plan", help="the dry run: say what would change, write nothing")
    dry.add_argument("--out", required=True, type=Path, help="where the snapshot is saved")
    live = commands.add_parser("apply", help="write the approved plan, at the owner's word")
    live.add_argument("--rows", required=True, type=int, help="the count the owner approved")
    live.add_argument("--hash", required=True, help="the hash the owner approved")
    live.add_argument("--words", required=True, help="the owner's own words, as he said them")
    live.add_argument("--snapshot", type=Path, help="a dry run's file, in place of a backup")
    for command in (dry, live):
        command.add_argument("step", nargs="?", help="a module in src/live_steps")
        command.add_argument("--put-back", type=Path, help="undo a write from its snapshot")
    return top


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        return asyncio.run(run(args))
    except service.Refused as refused:
        print(f"Refused: {refused} Nothing was written.", file=sys.stderr)
        return REFUSED
    except service.Unsure as unsure:
        print(f"Not known: {unsure}", file=sys.stderr)
        return UNSURE


if __name__ == "__main__":
    raise SystemExit(main())
