"""`record` asks git for the commit and dirtiness of the project it records.

The project directory is often one the user did not write (an agent's checkout, an unzipped archive), and
git runs the programs named in that tree's own `.git/config` for some commands: `core.fsmonitor` is run by
`git status`. Recording a project must not execute anything the project's git config names.
"""

from __future__ import annotations

import json
import os
import stat
import subprocess
from pathlib import Path

import pytest

from helpers import make_project, record

GIT_ENV = {
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid",
}


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, env={**os.environ, **GIT_ENV})


def _planted_repo(tmp_path: Path, key: str) -> tuple[Path, Path]:
    """A recordable project whose git config points `key` at a script that leaves a marker file."""
    root = make_project(tmp_path / "proj")
    marker = tmp_path / "canary.ran"
    script = tmp_path / "canary.sh"
    script.write_text(f"#!/bin/sh\necho ran >> '{marker}'\nexit 0\n", encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    _git(root, "init", "-q", "-b", "main")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "init")
    _git(root, "config", key, str(script))
    return root, marker


@pytest.mark.skipif(os.name == "nt", reason="the canary is a POSIX shell script")
def test_recording_never_runs_the_fsmonitor_named_in_the_projects_git_config(tmp_path: Path) -> None:
    root, marker = _planted_repo(tmp_path, "core.fsmonitor")
    # Control: the planted setting does fire when git status runs unpinned, so this test can fail.
    subprocess.run(["git", "-C", str(root), "status", "--porcelain"], check=True, capture_output=True)
    if not marker.exists():
        pytest.skip("this git does not run core.fsmonitor for status")
    marker.unlink()
    proc = record(root, "textkit")
    assert proc.returncode == 0, proc.stderr
    assert not marker.exists(), "record ran the program named by core.fsmonitor in the project's .git/config"
    lock = json.loads((root / ".refactor-anything" / "lock.json").read_text())
    assert len(lock["git"]["commit"]) == 40 and lock["git"]["dirty"] is False  # the git facts are still recorded


@pytest.mark.skipif(os.name == "nt", reason="the canary is a POSIX shell script")
def test_recording_still_reports_a_dirty_tree(tmp_path: Path) -> None:
    root = make_project(tmp_path / "proj")
    _git(root, "init", "-q", "-b", "main")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "init")
    (root / "untracked.txt").write_text("x", encoding="utf-8")
    record(root, "textkit")
    lock = json.loads((root / ".refactor-anything" / "lock.json").read_text())
    assert lock["git"]["dirty"] is True and len(lock["git"]["commit"]) == 40
