"""`scripts/names-guard.py`: no change adds a member's first name to this public repository (AS7).

Every name here is invented. Each case is a small git repository of its own, holding a copy of
the guard and an allow-list, and every run checks that the guard printed no name.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]
GUARD = REPO_ROOT / "scripts" / "names-guard.py"
ALLOW_LIST = REPO_ROOT / "scripts" / "names-guard-allow.txt"
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "ci.yml"

#: Two invented members. "Will" is an everyday word as well, so it counts only as "Will" (AV3).
NAMES = "Wren, Will"


class Repo:
    """A repository whose first commit is where `origin/main` stands."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.git("init", "--quiet", "--initial-branch=main")
        self.write("scripts/names-guard-allow.txt", "# Allowed\nwill\nWren Day\n")
        shutil.copy(GUARD, root / "scripts" / "names-guard.py")
        self.write("STATUS.md", "One\nWren was here before the guard\nThree\n")
        self.base = self.commit()
        self.git("update-ref", "refs/remotes/origin/main", self.base)

    def git(self, *args: str) -> str:
        identity = ("-c", "user.name=Test", "-c", "user.email=test@example.invalid")
        done = subprocess.run(
            ["git", "-C", str(self.root), *identity, "-c", "commit.gpgsign=false", *args],
            capture_output=True,
            text=True,
            check=True,
        )
        return done.stdout.strip()

    def write(self, path: str, text: str) -> None:
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8", newline="")

    def commit(self) -> str:
        self.git("add", "--all")
        self.git("commit", "--quiet", "--allow-empty", "--message=change")
        return self.git("rev-parse", "HEAD")

    def guard(
        self, base: str | None = None, *, names: str | None = NAMES, actions: bool = False
    ) -> subprocess.CompletedProcess[str]:
        env = {k: v for k, v in os.environ.items() if k not in ("MEMBER_NAMES", "GITHUB_ACTIONS")}
        if names is not None:
            env["MEMBER_NAMES"] = names
        if actions:
            env["GITHUB_ACTIONS"] = "true"
        done = subprocess.run(
            [sys.executable, "scripts/names-guard.py", self.base if base is None else base],
            capture_output=True,
            text=True,
            check=False,
            cwd=self.root,
            env=env,
            timeout=60,
        )
        printed = (done.stdout + done.stderr).casefold()
        assert "wren" not in printed and "will" not in printed, "the guard printed a name"
        assert "traceback" not in printed, done.stderr
        return done


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    return Repo(tmp_path)


@pytest.mark.parametrize(
    "line",
    [
        "Wren has no phone getting notifications.",
        "the first push went to Mark and wren",
        "(WREN)",
        "Wren's phone",
        "Wren’s phone",
        "person:p-wren:notifications",
        "WREN_ID = 7",
        "const wrenPhone = 1",
        "if (isWren) return",
        "asked Will about it",
    ],
)
def test_an_added_name_fails_and_is_told_by_file_and_line(repo: Repo, line: str) -> None:
    repo.write("docs/notes.md", f"First\n{line}\nLast\n")
    repo.commit()

    done = repo.guard()

    assert done.returncode == 1
    assert "docs/notes.md:2 adds a member's first name." in done.stdout
    assert "1 found (2 names looked for in 3 added lines of 1 files)" in done.stdout


@pytest.mark.parametrize(
    "line",
    [
        "Mark and one member, one device each",
        "a wrench, a WRENCH and willing hands",
        "it will run again at 08:00",
        "Wren Day, played by nobody real",
        "“Wren Day” and will",
        "Wren Day, then Wren Day again",
    ],
)
def test_other_words_and_allowed_phrases_pass(repo: Repo, line: str) -> None:
    repo.write("docs/notes.md", f"{line}\n")
    repo.commit()

    done = repo.guard()

    assert done.returncode == 0, done.stdout
    assert done.stdout == (
        "Names guard: none found (2 names looked for in 1 added lines of 1 files).\n"
    )


@pytest.mark.parametrize(
    "line",
    [
        "Wren Day, and Wren herself",  # one use is the phrase, the other is not
        "Wren Dayton",  # the phrase is not a whole one
        "WREN DAY",  # letter for letter
        "Will it run?",  # the everyday word is allowed in small letters only
    ],
)
def test_an_allowed_phrase_excuses_only_itself(repo: Repo, line: str) -> None:
    repo.write("docs/notes.md", f"{line}\n")
    repo.commit()

    assert repo.guard().returncode == 1


@pytest.mark.parametrize(
    "line",
    [
        "const most = Math.max(first, second) + will",
        "WILL_RUN = willRun or will_run  # WILL",
        "Field(max_length=80, will=True)",
        "isWill, theWillOf, Willing, Willow, Will_run, goodwill",
    ],
)
def test_a_name_that_is_an_everyday_word_is_no_match_in_ordinary_code(
    repo: Repo, line: str
) -> None:
    """AV3: with nothing in the allow-list for it. The guard could not be given one name here,
    as it is a word on hundreds of lines of code."""
    repo.write("scripts/names-guard-allow.txt", "# Allowed\n")
    repo.commit()
    repo.write("src/code.ts", f"{line}\n")
    repo.commit()

    assert repo.guard().returncode == 0


@pytest.mark.parametrize(
    "line",
    [
        "asked Will about it",
        "Will has no phone",
        "Will's phone, not Will’s",
        "(Will)",
        "name: 'Will',",
        "person-Will-notifications",
    ],
)
def test_an_everyday_word_written_as_a_name_still_fails(repo: Repo, line: str) -> None:
    repo.write("docs/notes.md", f"{line}\n")
    repo.commit()

    assert repo.guard().returncode == 1


def test_a_path_that_only_holds_a_names_letters_is_told_whole(repo: Repo) -> None:
    """Printed as "docs/…ch.md" it would have told the name."""
    repo.write("docs/goodwill.md", "asked Will about it\n")
    repo.commit()

    env = {**os.environ, "MEMBER_NAMES": NAMES}
    env.pop("GITHUB_ACTIONS", None)
    done = subprocess.run(
        [sys.executable, "scripts/names-guard.py", repo.base],
        capture_output=True,
        text=True,
        check=False,
        cwd=repo.root,
        env=env,
        timeout=60,
    )

    assert "docs/goodwill.md:1 adds a member's first name." in done.stdout


def test_a_name_alone_in_the_allow_list_allows_nothing(repo: Repo) -> None:
    repo.write("scripts/names-guard-allow.txt", "# Allowed\nwill\nWren Day\nWren\n")
    repo.write("docs/notes.md", "Wren has no phone\n")
    repo.commit()

    done = repo.guard()

    # Both the line it was meant to excuse and the entry itself, one more public line.
    assert done.returncode == 1
    assert "docs/notes.md:1 adds" in done.stdout
    assert "scripts/names-guard-allow.txt:4 adds" in done.stdout


def test_a_removed_line_and_an_untouched_one_pass(repo: Repo) -> None:
    repo.write("STATUS.md", "One\nA member was here before the guard\nThree\n")
    repo.commit()
    assert repo.guard().returncode == 0

    # What was there already is not this change's: only the line beside it was added.
    repo.git("checkout", "--quiet", repo.base, "--", "STATUS.md")
    repo.write("STATUS.md", (repo.root / "STATUS.md").read_text() + "Four\n")
    repo.commit()
    done = repo.guard()
    assert done.returncode == 0
    assert "in 1 added lines of 1 files" in done.stdout


def test_the_line_number_is_right_whatever_the_lines_look_like(repo: Repo) -> None:
    before = [f"line {n}" for n in range(1, 41)]
    before[4] = "-- a rule"
    repo.write("notes.md", "\n".join(before) + "\n")
    start = repo.commit()
    after = list(before)
    after[4] = "++ b/elsewhere.md"  # in a diff this reads "+++ b/elsewhere.md"
    after[9:9] = ["@@ -1 +1 @@", "after a lone carriage return\rWren", "Wren"]
    after[-1] = "Will said so"
    repo.write("notes.md", "\n".join(after))
    repo.commit()

    done = repo.guard(start)

    assert done.returncode == 1
    assert [line for line in done.stdout.splitlines() if " adds " in line] == [
        "notes.md:11 adds a member's first name.",
        "notes.md:12 adds a member's first name.",
        "notes.md:43 adds a member's first name.",
    ]


def test_a_new_path_that_holds_a_name_fails_with_the_name_taken_out(repo: Repo) -> None:
    repo.write("docs/people/wren notes.md", "Nothing here\n")
    repo.commit()

    done = repo.guard()

    assert done.returncode == 1
    assert "docs/people/… notes.md: a member's first name is in this new path." in done.stdout


def test_a_path_with_a_space_or_an_accent_is_told_as_it_is(repo: Repo) -> None:
    repo.write("docs/two words.md", "Wren\n")
    repo.write("docs/amélie.md", "Wren\n")
    repo.commit()

    done = repo.guard()

    assert "docs/two words.md:1 adds" in done.stdout
    assert "docs/amélie.md:1 adds" in done.stdout


def test_a_moved_file_is_not_all_added_again(repo: Repo) -> None:
    repo.write("old.md", "Wren was here before\n" + "a line\n" * 30)
    start = repo.commit()
    repo.git("mv", "old.md", "new.md")
    repo.commit()

    assert repo.guard(start).returncode == 0


def test_a_lock_file_is_not_read(repo: Repo) -> None:
    repo.write("pnpm-lock.yaml", "integrity: sha512-9/Wren+7\n")
    repo.commit()

    done = repo.guard()

    assert done.returncode == 0
    assert "in 0 added lines of 0 files" in done.stdout


@pytest.mark.parametrize("base", ["", "0" * 40, "f" * 40])
def test_with_no_commit_to_compare_it_starts_where_the_branch_left_main(
    repo: Repo, base: str
) -> None:
    """A new branch's push names forty zeros; a run by hand names nothing."""
    repo.write("docs/notes.md", "Wren\n")
    repo.commit()
    repo.write("docs/more.md", "Nothing here\n")
    repo.commit()

    done = repo.guard(base)

    assert done.returncode == 1
    assert "docs/notes.md:1 adds" in done.stdout


def test_by_hand_it_reads_work_not_committed_yet(repo: Repo) -> None:
    repo.write("STATUS.md", "One\nWren was here before the guard\nThree\nWren again\n")

    done = repo.guard("")

    assert done.returncode == 1
    assert "STATUS.md:4 adds" in done.stdout


@pytest.mark.parametrize("names", [None, "", "  \n"])
def test_without_the_secret_it_says_it_checked_nothing_and_passes(
    repo: Repo, names: str | None
) -> None:
    repo.write("docs/notes.md", "Wren has no phone\n")
    repo.commit()

    done = repo.guard(names=names)

    assert done.returncode == 0
    assert "MEMBER_NAMES is not set, so this checked nothing." in done.stdout
    assert "none found" not in done.stdout


def test_a_secret_with_no_name_in_it_is_not_a_pass(repo: Repo) -> None:
    done = repo.guard(names=", ;")

    assert done.returncode == 2
    assert "holds no name" in done.stdout


def test_a_history_it_cannot_compare_with_is_not_a_pass(repo: Repo) -> None:
    repo.git("update-ref", "-d", "refs/remotes/origin/main")

    done = repo.guard("")

    assert done.returncode == 2
    assert "Names guard could not check: git merge-base stopped" in done.stdout


@pytest.mark.parametrize("names", ["Wren,Will", "Wren\nWill\n", " Wren ; Will B", '"Wren" "Will"'])
def test_the_names_are_read_however_they_are_parted(repo: Repo, names: str) -> None:
    repo.write("docs/notes.md", "Wren\nWill\nB\n")
    repo.commit()

    done = repo.guard(names=names)

    assert done.returncode == 1
    assert "2 found (2 names looked for in 3 added lines of 1 files)" in done.stdout


def test_in_github_actions_each_match_is_marked_on_its_line(repo: Repo) -> None:
    repo.write("docs/notes, more.md", "Wren\n")
    repo.commit()

    found = repo.guard(actions=True)
    unchecked = repo.guard(names=None, actions=True)

    assert (
        "::error file=docs/notes%2C more.md,line=1::"
        "docs/notes, more.md:1 adds a member's first name.\n"
    ) in found.stdout
    assert unchecked.stdout.startswith("::warning::Names guard: MEMBER_NAMES is not set")


# ---------------------------------------------------------------------------
# This repository's own copy
# ---------------------------------------------------------------------------


def test_ci_runs_it_on_every_change_with_the_secret_and_the_whole_history() -> None:
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    (job,) = [
        job
        for job in workflow["jobs"].values()
        if any("names-guard.py" in step.get("run", "") for step in job["steps"])
    ]
    (step,) = [step for step in job["steps"] if "names-guard.py" in step.get("run", "")]

    assert "if" not in job and "if" not in step
    assert not step.get("continue-on-error") and not job.get("continue-on-error")
    assert step["env"]["MEMBER_NAMES"] == "${{ secrets.MEMBER_NAMES }}"
    # A pull request is checked out as its merge, whose first parent is the branch it goes to.
    assert step["env"]["BASE"] == (
        "${{ github.event_name == 'pull_request' && 'HEAD^1' || github.event.before }}"
    )
    assert step["run"] == 'python3 scripts/names-guard.py "$BASE"'
    assert step["working-directory"] == "${{ github.workspace }}"
    (checkout,) = [s for s in job["steps"] if s.get("uses", "").startswith("actions/checkout@")]
    assert checkout["with"]["fetch-depth"] == 0


def test_no_entry_in_the_allow_list_is_one_capitalised_word() -> None:
    """It would allow nothing, and could be a member's name in a public file."""
    lines = [line.strip() for line in ALLOW_LIST.read_text(encoding="utf-8").splitlines()]
    entries = [line for line in lines if line and not line.startswith("#")]

    assert [entry for entry in entries if " " not in entry and entry != entry.lower()] == []


def test_the_guard_can_be_run_by_itself() -> None:
    assert os.access(GUARD, os.X_OK)
