"""AS11 (DS57-05): the stored copies are kept by kind, and what is in doubt is kept.

The first list is the real one, read from GitHub on 27 Dec 2026: four scheduled copies and four
run by hand. No test here can delete anything: ``gh`` is replaced by a recorder.
"""

from __future__ import annotations

import json
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import yaml

from src.scripts import backup as command
from src.services.backup_keep import KEEP, Copy, to_delete

WORKFLOW = Path(__file__).resolve().parents[3] / ".github" / "workflows" / "backup.yml"

HELD = [
    ("2026-12-27T10:37:06Z", "52095815268", "schedule"),
    ("2026-12-23T00:10:41Z", "51205092754", "workflow_dispatch"),
    ("2026-12-20T09:38:39Z", "50608523256", "schedule"),
    ("2026-12-13T18:10:38Z", "49144979135", "schedule"),
    ("2026-12-12T12:24:02Z", "48973685593", "workflow_dispatch"),
    ("2026-12-12T10:58:10Z", "48965859614", "workflow_dispatch"),
    ("2026-12-11T18:46:45Z", "48850675624", "workflow_dispatch"),
    ("2026-12-06T12:20:33Z", "47648572354", "schedule"),
]


def copy(created: str, run: str, event: str | None) -> Copy:
    return Copy(int(run) % 10**9, f"db-backup-{created[:10]}-{run}", created, run, event)


REAL = [copy(*one) for one in HELD]
NEW_YEAR = copy("2027-01-01T11:00:00Z", "53000000000", "schedule")


def runs(copies: object) -> list[str]:
    return [one.run for one in copies]  # type: ignore[attr-defined]


def test_the_numbers_are_the_approved_ones() -> None:
    assert KEEP == {"schedule": 8, "workflow_dispatch": 3}


def test_the_next_real_run_takes_the_oldest_copy_by_hand_and_no_scheduled_one() -> None:
    """The old rule would have taken 6 Dec's scheduled copy on 1 Jan; this takes 11 Dec's."""
    assert runs(to_delete([*REAL, NEW_YEAR], NEW_YEAR.run).delete) == ["48850675624"]


def test_a_run_by_hand_never_pushes_out_a_scheduled_copy() -> None:
    by_hand = [
        copy(f"2027-01-{day:02}T09:00:00Z", f"5400000000{day}", "workflow_dispatch")
        for day in range(1, 6)
    ]
    gone = to_delete([*REAL, *by_hand], by_hand[-1].run).delete
    assert {one.event for one in gone} == {"workflow_dispatch"} and len(gone) == 6


def test_a_ninth_scheduled_copy_pushes_out_the_oldest_and_nothing_by_hand() -> None:
    scheduled = [
        copy(f"2027-01-{day:02}T09:00:00Z", f"5400000000{day}", "schedule") for day in range(1, 6)
    ]
    mixed = [one for one in REAL if one.run != "48850675624"]
    assert runs(to_delete([*mixed, *scheduled], scheduled[-1].run).delete) == ["47648572354"]


def test_the_order_of_the_list_does_not_matter() -> None:
    copies = [*REAL, NEW_YEAR]
    assert to_delete(copies, NEW_YEAR.run) == to_delete(copies[::-1], NEW_YEAR.run)


@pytest.mark.parametrize("event", [None, "", "push", "repository_dispatch"])
def test_a_copy_of_unknown_kind_is_kept_named_and_not_counted(event: str | None) -> None:
    odd = [copy(f"2026-10-{day:02}T09:00:00Z", f"4000000000{day}", event) for day in range(1, 6)]
    verdict = to_delete([*odd, *REAL, NEW_YEAR], NEW_YEAR.run)
    assert set(verdict.unknown) == set(odd)
    assert runs(verdict.delete) == ["48850675624"]


@pytest.mark.parametrize("event", sorted(KEEP))
def test_the_copy_just_taken_is_never_deleted(event: str) -> None:
    """Even dated before every other of its kind, by a clock that is wrong."""
    now = copy("2020-01-01T00:00:00Z", "53000000001", event)
    many = [copy(f"2026-11-{day:02}T09:00:00Z", f"4500000000{day}", event) for day in range(10, 20)]
    verdict = to_delete([*many, now], now.run)
    assert now not in verdict.delete and len(verdict.delete) == 11 - KEEP[event]


@pytest.mark.parametrize("held", [[], REAL])
def test_a_list_without_the_copy_just_taken_deletes_nothing(held: list[Copy]) -> None:
    verdict = to_delete([*held, *held], "53000000000")
    assert verdict.delete == () and verdict.held is not None


def test_eight_scheduled_copies_reach_back_about_six_weeks() -> None:
    """What the runbook says: the monthly drill's copy is one of the eight, so not eight weeks."""
    start = datetime(2027, 1, 1, tzinfo=UTC)
    days = [start + timedelta(days=n) for n in range(5 * 365)]
    taken = [day for day in days for due in (day.weekday() == 6, day.day == 1) if due]
    reach = [(taken[n] - taken[n - 7]).days / 7 for n in range(7, len(taken))]
    assert min(reach) >= 5 and max(reach) <= 6.2
    assert 5.5 < sum(reach) / len(reach) < 6


# ---------------------------------------------------------------------------
# The command the workflow runs
# ---------------------------------------------------------------------------


class Github:
    """``gh api`` over a list of copies, recording every call and deleting nothing."""

    def __init__(self, copies: list[Copy]) -> None:
        self.copies = copies
        self.calls: list[tuple[str, ...]] = []
        self.refuses = ""

    def __call__(self, *args: str) -> str:
        self.calls.append(args)
        if self.refuses and self.refuses in " ".join(args):
            raise subprocess.CalledProcessError(1, "gh", stderr="HTTP 502")
        if "DELETE" in args:
            return ""
        if "actions/artifacts" in " ".join(args):
            return "".join(
                json.dumps([one.id, one.name, one.created, int(one.run)]) + "\n"
                for one in self.copies
            )
        [event] = [one.event for one in self.copies if args[0].endswith(f"/runs/{one.run}")]
        return f"{event}\n"

    @property
    def deleted(self) -> list[str]:
        return [call[-1] for call in self.calls if "DELETE" in call]


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch) -> Github:
    fake = Github([*REAL, NEW_YEAR])
    monkeypatch.setattr(command, "_gh", fake)
    monkeypatch.setenv("GITHUB_REPOSITORY", "someone/app")
    monkeypatch.setenv("GITHUB_RUN_ID", NEW_YEAR.run)
    return fake


def test_the_step_deletes_exactly_the_one(
    github: Github, capsys: pytest.CaptureFixture[str]
) -> None:
    assert command.main(["keep"]) == 0
    [gone] = [one for one in REAL if one.run == "48850675624"]
    assert github.deleted == [f"repos/someone/app/actions/artifacts/{gone.id}"]
    said = capsys.readouterr().out
    assert f"Deleting {gone.name} (by hand)" in said
    assert said.count("Kept ") == 8 and f"Kept {NEW_YEAR.name} (scheduled)" in said


def test_a_dry_run_only_reads(github: Github, capsys: pytest.CaptureFixture[str]) -> None:
    assert command.main(["keep", "--dry-run"]) == 0
    assert github.deleted == []
    assert "Would delete db-backup-2026-12-11-48850675624" in capsys.readouterr().out


def test_a_list_that_fails_deletes_nothing_and_fails_the_step(
    github: Github, capsys: pytest.CaptureFixture[str]
) -> None:
    github.refuses = "actions/artifacts?"
    assert command.main(["keep"]) == 1
    assert github.deleted == [] and "HTTP 502" in capsys.readouterr().err


def test_an_empty_list_deletes_nothing(github: Github, capsys: pytest.CaptureFixture[str]) -> None:
    github.copies = []
    assert command.main(["keep"]) == 0
    assert github.deleted == [] and "Nothing was deleted" in capsys.readouterr().out


def test_a_run_github_will_not_describe_keeps_its_copy(
    github: Github, capsys: pytest.CaptureFixture[str]
) -> None:
    github.refuses = "runs/48850675624"
    assert command.main(["keep"]) == 0
    assert github.deleted == []
    assert "Kept db-backup-2026-12-11-48850675624: what started" in capsys.readouterr().out


def test_a_delete_that_fails_fails_the_step(
    github: Github, capsys: pytest.CaptureFixture[str]
) -> None:
    github.refuses = "DELETE"
    assert command.main(["keep"]) == 1
    assert "was not deleted" in capsys.readouterr().err


def test_the_step_needs_to_know_its_own_run(
    github: Github, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("GITHUB_RUN_ID")
    assert command.main(["keep"]) == 1
    assert github.calls == []


def test_the_workflow_keeps_by_this_rule_and_no_other() -> None:
    """After the copy is stored, before the run is recorded, and nowhere in shell."""
    text = WORKFLOW.read_text()
    job = yaml.safe_load(text)["jobs"]["backup"]
    steps = [str(step.get("run") or step.get("uses")) for step in job["steps"]]
    [keep] = [n for n, step in enumerate(steps) if "backup keep" in step]
    assert steps[keep].strip() == "python -m src.scripts.backup keep"
    [upload] = [n for n, step in enumerate(steps) if "upload-artifact" in step]
    [beat] = [n for n, step in enumerate(steps) if "backup beat" in step]
    assert upload < keep < beat
    assert "DELETE" not in text and "GH_TOKEN" in job["steps"][keep]["env"]
    # The job's own environment, which the command's imports are found through.
    assert job["defaults"]["run"]["working-directory"] == "apps/api"
    assert job["env"]["PYTHONPATH"] == "."
