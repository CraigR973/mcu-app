"""Take a copy of the database, or restore one and check it — Batch X4 (DS44-03, #257).

``.github/workflows/backup.yml`` runs both, weekly and in the monthly drill. By hand::

    BACKUP_DATABASE_URL=... PYTHONPATH=apps/api \\
      apps/api/.venv/bin/python3.12 -m src.scripts.backup dump --out /tmp/copy

    RESTORE_DATABASE_URL=... PYTHONPATH=apps/api \\
      apps/api/.venv/bin/python3.12 -m src.scripts.backup restore --from /tmp/copy

``dump`` reads through ``BACKUP_DATABASE_URL`` (the ``mcu_backup`` role), in one read-only
snapshot, and exits 1 when the role can read a credential or cannot read a table it should.
``restore`` migrates the database at ``RESTORE_DATABASE_URL`` to the copy's revision with
Alembic, loads it, and exits 1 when any table's rows differ from the manifest. ``beat`` (AG2,
DS50-01) records the run's outcome as the ``backup`` heartbeat, through the one function the
role may call (migration 079), so the daily check sees a backup that failed or stopped. ``keep``
(AS11, DS57-05) deletes the stored copies past the newest of their kind
(:mod:`src.services.backup_keep`), through ``gh``; with ``--dry-run`` it only reads. Both
addresses come from the environment, never the command line, so a password reaches neither
``ps`` nor the shell history; neither is ever printed.

Restoring production is ``docs/restore-runbook.md``: into a new Neon branch first, never
over the live database.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import psycopg2

from src.services import backup_keep, heartbeat
from src.services.backup import BackupPolicyError, Manifest, dump, restore, summary

API_DIR = Path(__file__).resolve().parents[2]


def _connect(url: str, *, readonly: bool) -> psycopg2.extensions.connection:
    connection = psycopg2.connect(url)
    if readonly:
        connection.set_session(isolation_level="REPEATABLE READ", readonly=True)
    else:
        # Asked for, never assumed: production's backup role is read-only by default
        # (`default_transaction_read_only`), and a definer function does not lift that, so on
        # 22 Nov the heartbeat's insert was refused. Read-write is not a write grant: the role
        # still writes nothing but its own heartbeat, through migration 079's function (#395).
        connection.set_session(readonly=False)
    return connection


def run_dump(out: Path) -> int:
    url = os.environ.get("BACKUP_DATABASE_URL", "")
    if not url:
        print("BACKUP_DATABASE_URL is not set.", file=sys.stderr)
        return 1
    connection = _connect(url, readonly=True)
    try:
        with connection.cursor() as cur:
            cur.execute("SELECT current_user")
            row = cur.fetchone()
            role = str(row[0]) if row else ""
            manifest = dump(cur, out, role=role)
        connection.rollback()
    except BackupPolicyError as exc:
        print(f"Not copied: {exc}", file=sys.stderr)
        return 1
    finally:
        connection.close()
    print(f"Copied {summary(manifest)}.")
    return 0


def migrate(url: str, revision: str) -> None:
    """``alembic upgrade <revision>`` against ``url``, as CI's migration job runs it."""
    env = {
        **os.environ,
        "DATABASE_URL": url,
        "PYTHONPATH": str(API_DIR),
        "JWT_ACCESS_SECRET": os.environ.get("JWT_ACCESS_SECRET", "restore-" + "x" * 32),
        "JWT_REFRESH_SECRET": os.environ.get("JWT_REFRESH_SECRET", "restore-" + "y" * 32),
    }
    subprocess.run(
        [
            sys.executable,
            "-m",
            "alembic",
            "--config",
            str(API_DIR / "alembic.ini"),
            "upgrade",
            revision,
        ],
        check=True,
        env=env,
        cwd=API_DIR,
        stdout=subprocess.DEVNULL,
    )


def code_head() -> str:
    """The newest migration in this checkout."""
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    head = ScriptDirectory.from_config(Config(str(API_DIR / "alembic.ini"))).get_current_head()
    return str(head)


def run_restore(source: Path, *, expect_head: bool = False) -> int:
    url = os.environ.get("RESTORE_DATABASE_URL", "")
    if not url:
        print("RESTORE_DATABASE_URL is not set.", file=sys.stderr)
        return 1
    manifest = Manifest.read(source)
    if expect_head and manifest.revision != code_head():
        # The drill's check that production is migrated to the code it runs. A restore of an
        # older copy into a new branch (the runbook) expects no such thing.
        print(
            f"The copy is at migration {manifest.revision}; the code's newest is {code_head()}.",
            file=sys.stderr,
        )
        return 1
    migrate(url, manifest.revision)
    connection = _connect(url, readonly=False)
    try:
        with connection.cursor() as cur:
            differences = restore(cur, source)
        if differences:
            connection.rollback()
            print("Restored rows differ from the copy:", file=sys.stderr)
            for line in differences:
                print(f"  {line}", file=sys.stderr)
            return 1
        connection.commit()
    except BackupPolicyError as exc:
        connection.rollback()
        print(f"Not restored: {exc}", file=sys.stderr)
        return 1
    finally:
        connection.close()
    print(f"Restored and checked {summary(manifest)}; every table's rows match the copy.")
    return 0


def beat_detail(outcome: str, *, drill: bool, run_id: str | None) -> dict[str, object]:
    """What the backup's heartbeat carries: the failure figure and cadence every beat has."""
    return {
        "failures": 0 if outcome == "ok" else 1,
        "cadenceHours": heartbeat.BY_JOB[heartbeat.BACKUP].cadence.total_seconds() / 3600,
        "drill": drill,
        "run": run_id,
    }


def run_beat(outcome: str, *, drill: bool) -> int:
    url = os.environ.get("BACKUP_DATABASE_URL", "")
    if not url:
        print("BACKUP_DATABASE_URL is not set.", file=sys.stderr)
        return 1
    detail = beat_detail(outcome, drill=drill, run_id=os.environ.get("GITHUB_RUN_ID"))
    connection = _connect(url, readonly=False)
    try:
        with connection.cursor() as cur:
            cur.execute(
                "SELECT record_backup_heartbeat(%s, %s::jsonb)", (outcome, json.dumps(detail))
            )
        connection.commit()
    finally:
        connection.close()
    print(f"Recorded the backup's heartbeat: {outcome}.")
    return 0


def _gh(*args: str) -> str:
    """``gh api``'s answer. ``GH_TOKEN`` is the workflow's own."""
    done = subprocess.run(["gh", "api", *args], check=True, capture_output=True, text=True)
    return done.stdout


def stored_copies(repo: str) -> list[backup_keep.Copy]:
    """Every copy GitHub holds, each with the event of the run that made it."""
    listed = _gh(
        "--paginate",
        f"repos/{repo}/actions/artifacts?per_page=100",
        "--jq",
        '.artifacts[] | select(.name | startswith("db-backup-")) | select(.expired | not) '
        "| [.id, .name, .created_at, .workflow_run.id] | @json",
    )
    copies = []
    for line in listed.splitlines():
        artifact, name, created, run = json.loads(line)
        event: str | None
        try:
            event = _gh(f"repos/{repo}/actions/runs/{run}", "--jq", ".event").strip()
        except subprocess.CalledProcessError:
            event = None  # kept, and named
        copies.append(backup_keep.Copy(artifact, name, created, str(run), event))
    return copies


def run_keep(repo: str, this_run: str, *, dry_run: bool) -> int:
    try:
        copies = stored_copies(repo)
    except subprocess.CalledProcessError as exc:
        print(f"::error::The stored copies could not be listed: {exc.stderr}", file=sys.stderr)
        print("Nothing was deleted.", file=sys.stderr)
        return 1
    verdict = backup_keep.to_delete(copies, this_run)
    for copy in verdict.unknown:
        print(f"::warning::Kept {copy.name}: what started its run could not be told.")
    if verdict.held is not None:
        print(f"::warning::Nothing was deleted: {verdict.held}.")
        return 0
    for copy in verdict.delete:
        print(f"{'Would delete' if dry_run else 'Deleting'} {copy.name} ({copy.kind})")
        if dry_run:
            continue
        try:
            _gh("-X", "DELETE", f"repos/{repo}/actions/artifacts/{copy.id}")
        except subprocess.CalledProcessError as exc:
            print(f"::error::{copy.name} was not deleted: {exc.stderr}", file=sys.stderr)
            return 1
    for kept in sorted(set(copies) - set(verdict.delete), key=lambda c: c.created, reverse=True):
        print(f"Kept {kept.name} ({kept.kind})")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    take = commands.add_parser("dump", help="copy the database through BACKUP_DATABASE_URL")
    take.add_argument("--out", type=Path, required=True)
    back = commands.add_parser("restore", help="load a copy into RESTORE_DATABASE_URL, check it")
    back.add_argument("--from", dest="source", type=Path, required=True)
    back.add_argument(
        "--expect-head",
        action="store_true",
        help="fail unless the copy is at this checkout's newest migration (the drill)",
    )
    mark = commands.add_parser("beat", help="record this run as the backup's heartbeat")
    mark.add_argument("--outcome", choices=("ok", "failed"), required=True)
    mark.add_argument("--drill", action="store_true", help="this run restored the copy too")
    keep = commands.add_parser("keep", help="delete stored copies past the newest of their kind")
    keep.add_argument("--dry-run", action="store_true", help="say what would go; delete nothing")
    args = parser.parse_args(argv)
    if args.command == "keep":
        repo, this_run = (os.environ.get(n, "") for n in ("GITHUB_REPOSITORY", "GITHUB_RUN_ID"))
        if not repo or not this_run:
            print("GITHUB_REPOSITORY and GITHUB_RUN_ID are not set.", file=sys.stderr)
            return 1
        return run_keep(repo, this_run, dry_run=args.dry_run)
    if args.command == "dump":
        return run_dump(args.out)
    if args.command == "beat":
        return run_beat(args.outcome, drill=args.drill)
    return run_restore(args.source, expect_head=args.expect_head)


if __name__ == "__main__":
    raise SystemExit(main())
