"""`.claude/hooks/session-start.sh`: a cloud session builds and tests on Node 24 (DECISIONS #472).

The hook only ever runs in a cloud container, so its real run is not proved here. What is: with
every outside command replaced by a stand-in, the image's Node 24 comes first on `PATH` for the
pnpm install and for the session's own commands, and an image without it is left as it was.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
HOOK = REPO_ROOT / ".claude" / "hooks" / "session-start.sh"

#: Every command the hook runs that is not the shell's own, so nothing is installed or started.
STAND_INS = ("chown", "su", "psql", "npm", "railway")


def _executable(path: Path, body: str = "exit 0") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!/bin/bash\n{body}\n", encoding="utf-8")
    path.chmod(0o755)


class Container:
    """A pretend cloud container: Node 22 on `PATH`, and Node 24 beside it when asked."""

    def __init__(self, root: Path, *, node24: bool) -> None:
        self.repo = root / "repo"
        self.node24 = root / "node24" / "bin"
        self.env_file = root / "session-env"
        self.installed_on = root / "installed-on"
        usual = root / "usual"
        for name in STAND_INS:
            _executable(usual / name)
        _executable(usual / "node", "echo v22")
        _executable(usual / "pnpm", f"node > '{self.installed_on}'")
        for name in ("python3.12", "pip", "alembic"):
            _executable(self.repo / "apps" / "api" / ".venv" / "bin" / name)
        if node24:
            _executable(self.node24 / "node", "echo v24")

        # The hook's own fixed folders, moved inside this test's.
        script = HOOK.read_text(encoding="utf-8")
        for fixed, here in (
            ("NODE24_BIN=/opt/node24/bin\n", f"NODE24_BIN={self.node24}\n"),
            ("LOG=/tmp/mcu-session-start.log\n", f"LOG={root / 'log'}\n"),
            ("PG_ROOT=/tmp/mcu-pg\n", f"PG_ROOT={root / 'pg'}\n"),
        ):
            assert script.count(fixed) == 1, fixed
            script = script.replace(fixed, here)
        self.hook = root / "hook.sh"
        self.hook.write_text(script, encoding="utf-8")
        self.path = f"{usual}{os.pathsep}/usr/bin{os.pathsep}/bin"

    def start(self, **extra: str) -> subprocess.CompletedProcess[str]:
        env = {
            "PATH": self.path,
            "CLAUDE_CODE_REMOTE": "true",
            "CLAUDE_PROJECT_DIR": str(self.repo),
            "CLAUDE_ENV_FILE": str(self.env_file),
            **extra,
        }
        return subprocess.run(
            ["bash", str(self.hook)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )

    def node_in_the_session(self) -> str:
        """The Node a later command of the session gets, once the hook's file has been read."""
        return subprocess.run(
            ["bash", "-c", f"source '{self.env_file}' && node"],
            env={"PATH": self.path},
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        ).stdout.strip()


@pytest.mark.parametrize(("node24", "version"), [(True, "v24"), (False, "v22")])
def test_the_install_and_the_session_use_node_24_where_the_image_has_it(
    tmp_path: Path, node24: bool, version: str
) -> None:
    container = Container(tmp_path, node24=node24)

    done = container.start()

    assert done.returncode == 0, done.stderr
    assert container.installed_on.read_text(encoding="utf-8").strip() == version
    assert container.node_in_the_session() == version
    # Without the folder, `PATH` is left alone; the database's address follows either way.
    told = container.env_file.read_text(encoding="utf-8")
    assert ("export PATH=" in told) is node24
    assert "export DATABASE_URL=" in told


def test_a_session_with_no_env_file_still_installs_on_node_24(tmp_path: Path) -> None:
    container = Container(tmp_path, node24=True)

    done = container.start(CLAUDE_ENV_FILE="")

    assert done.returncode == 0, done.stderr
    assert container.installed_on.read_text(encoding="utf-8").strip() == "v24"
    assert not container.env_file.exists()


def test_the_hook_does_nothing_outside_the_cloud(tmp_path: Path) -> None:
    container = Container(tmp_path, node24=True)

    done = container.start(CLAUDE_CODE_REMOTE="")

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert not container.installed_on.exists()
    assert not container.env_file.exists()
