"""`scripts/push-window.sh`: no push to `main` while a Railway job is due (STATUS gotcha 38)."""

from __future__ import annotations

import os
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = REPO_ROOT / "scripts" / "push-window.sh"
RAILWAY = REPO_ROOT / ".railway" / "railway.ts"


def _run(*args: str, script: Path = SCRIPT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(script), *args], capture_output=True, text=True, check=False, timeout=60
    )


def _at(when: str) -> subprocess.CompletedProcess[str]:
    """Ask about a UTC time, written "2027-01-05 02:10" or with seconds."""
    moment = datetime.fromisoformat(when).replace(tzinfo=UTC)
    return _run(str(int(moment.timestamp())))


def test_the_script_knows_every_schedule_railway_runs() -> None:
    railway = RAILWAY.read_text(encoding="utf-8")
    scheduled = re.findall(r"""cronSchedule:\s*['"`]([^'"`]+)['"`]""", railway)

    # A schedule written some other way (a constant, a helper) would slip past the pattern.
    assert len(scheduled) == len(re.findall(r"\bcronSchedule\s*:", railway))
    assert scheduled

    known = _run("--schedules")
    assert known.returncode == 0, known.stderr
    assert sorted(known.stdout.splitlines()) == sorted(scheduled), (
        "scripts/push-window.sh and .railway/railway.ts disagree: give each job's "
        "cronSchedule a line in the script's SCHEDULES, and drop any that is gone."
    )


def test_the_script_can_be_run_as_the_procedure_runs_it() -> None:
    assert os.access(SCRIPT, os.X_OK)


# 5 Jan is an ordinary day; the 04:00 job runs on the 1st, 2nd, 15th and 16th.
@pytest.mark.parametrize(
    ("when", "job"),
    [
        # 02:00, the disc specs
        ("2027-01-05 01:50", "cron-specs (02:00 UTC)"),
        ("2027-01-05 02:00", "cron-specs (02:00 UTC)"),
        ("2027-01-05 02:10:59", "cron-specs (02:00 UTC)"),
        # 03:00, the shops
        ("2027-01-05 02:50", "cron-scrape (03:00 UTC)"),
        ("2027-01-05 03:00", "cron-scrape (03:00 UTC)"),
        ("2027-01-05 03:10", "cron-scrape (03:00 UTC)"),
        # 08:00, the reminders
        ("2027-01-05 07:50", "cron-reminders (08:00 UTC)"),
        ("2027-01-05 08:00", "cron-reminders (08:00 UTC)"),
        ("2027-01-05 08:10", "cron-reminders (08:00 UTC)"),
        # :20 past every even hour, eBay
        ("2027-01-05 00:10", "cron-ebay (00:20 UTC)"),
        ("2027-01-05 00:30", "cron-ebay (00:20 UTC)"),
        ("2027-01-05 02:11", "cron-ebay (02:20 UTC)"),
        ("2027-01-05 14:10", "cron-ebay (14:20 UTC)"),
        ("2027-01-05 14:20", "cron-ebay (14:20 UTC)"),
        ("2027-01-05 14:30", "cron-ebay (14:20 UTC)"),
        ("2027-01-05 22:25", "cron-ebay (22:20 UTC)"),
        # 04:00 on four days of the month, the valuation
        ("2027-01-01 03:50", "cron-values (04:00 UTC)"),
        ("2027-01-02 04:00", "cron-values (04:00 UTC)"),
        ("2027-01-15 04:05", "cron-values (04:00 UTC)"),
        ("2027-01-16 04:09", "cron-values (04:00 UTC)"),
        ("2028-02-15 03:55", "cron-values (04:00 UTC)"),
        # UTC in summer too: 08:00 UTC is 09:00 in Britain, and the window does not move.
        ("2027-07-05 08:00", "cron-reminders (08:00 UTC)"),
    ],
)
def test_no_push_while_a_job_is_due(when: str, job: str) -> None:
    result = _at(when)

    assert result.returncode == 1, result.stdout + result.stderr
    assert job in result.stdout


@pytest.mark.parametrize(
    "when",
    [
        # A minute outside each window
        "2027-01-05 01:49:59",
        "2027-01-05 02:31",
        "2027-01-05 02:49",
        "2027-01-05 03:11",
        "2027-01-05 07:49",
        "2027-01-05 08:31",
        "2027-01-05 00:09",
        "2027-01-05 00:31",
        "2027-01-05 14:09",
        "2027-01-05 14:31",
        "2027-01-01 03:49",
        "2027-01-01 04:31",
        # Odd hours have no eBay pass
        "2027-01-05 13:20",
        "2027-01-05 23:20",
        # 04:00 is not a job's time on other days
        "2027-01-03 03:55",
        "2027-01-14 04:00",
        "2027-01-17 04:00",
        "2027-01-31 04:00",
        "2028-02-29 04:00",
        "2028-03-03 04:00",
        # Either side of a month's end
        "2027-01-31 23:59",
        "2027-02-01 00:00",
    ],
)
def test_a_push_is_clear_outside_the_windows(when: str) -> None:
    result = _at(when)

    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.startswith("Clear to push main:")


@pytest.mark.parametrize(
    ("when", "next_clear"),
    [
        ("2027-01-05 01:55", "02:31"),  # runs on into the 02:20 pass's window
        ("2027-01-05 02:55", "03:11"),
        ("2027-01-05 07:55", "08:31"),  # and into the 08:20 one
        ("2027-01-15 03:55", "04:31"),
        ("2027-01-05 12:30", "12:31"),
    ],
)
def test_it_says_when_the_next_clear_minute_is(when: str, next_clear: str) -> None:
    result = _at(when)

    assert result.returncode == 1, result.stdout + result.stderr
    assert result.stdout.strip().endswith(f"Next clear minute: {next_clear} UTC.")


def test_with_no_time_given_it_reads_the_clock() -> None:
    before = datetime.now(UTC)
    result = _run()
    after = datetime.now(UTC)

    assert result.returncode in (0, 1), result.stderr
    said = {f"{moment:%H:%M} UTC" for moment in (before, after)}
    assert any(time in result.stdout for time in said), result.stdout


def test_a_time_it_cannot_read_is_not_clear() -> None:
    result = _run("tea-time")

    assert result.returncode == 2
    assert "Do not push" in result.stderr


@pytest.mark.parametrize("schedule", ["0 8 * * 1", "0 8-10 * * *", "0 8 */2 * *", "0 8 * *"])
def test_a_schedule_it_cannot_read_is_not_clear(tmp_path: Path, schedule: str) -> None:
    """A form the script does not understand must not read as "no job is due"."""
    source = SCRIPT.read_text(encoding="utf-8")
    changed = tmp_path / "push-window.sh"
    changed.write_text(source.replace("0 8 * * *|", f"{schedule}|"), encoding="utf-8")
    assert changed.read_text(encoding="utf-8") != source

    result = _run("0", script=changed)

    assert result.returncode == 2, result.stdout + result.stderr
    assert schedule in result.stderr
