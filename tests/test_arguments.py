"""Awkward argument values must be one-line exit-2 errors, never a traceback or a silent pass."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from helpers import make_project, ra, record


@pytest.fixture()
def locked(tmp_path: Path) -> Path:
    root = make_project(tmp_path)
    record(root, "textkit")
    return root


def _clean_error(p: "object", needle: str) -> None:
    assert p.returncode == 2, (p.returncode, p.stdout, p.stderr)  # type: ignore[attr-defined]
    assert "Traceback" not in p.stderr and needle in p.stderr  # type: ignore[attr-defined]


@pytest.mark.parametrize("flag,value", [
    ("--timeout", "nan"), ("--timeout", "inf"), ("--timeout", "0"), ("--timeout", "-1"), ("--timeout", "soon"),
    ("--limit", "-1"),
])
def test_check_rejects_bad_numbers(locked: Path, flag: str, value: str) -> None:
    _clean_error(ra(locked, "check", flag, value), f"argument {flag}")


@pytest.mark.parametrize("flag,value", [
    ("--jobs", "0"), ("--jobs", "-2"), ("--memory-mb", "0"), ("--memory-mb", "-5"),
    ("--per-function", "0"), ("--per-function", "-1"), ("--min", "nan"), ("--min", "150"), ("--min", "-3"),
    ("--limit", "-1"),
])
def test_strength_rejects_bad_numbers(locked: Path, flag: str, value: str) -> None:
    _clean_error(ra(locked, "strength", flag, value), f"argument {flag}")


@pytest.mark.parametrize("flag,value", [("--rounds", "0"), ("--timeout", "nan"), ("--timeout", "-1")])
def test_go_rejects_bad_numbers(locked: Path, flag: str, value: str) -> None:
    _clean_error(ra(locked, "go", flag, value, "tidy it"), f"argument {flag}")


@pytest.mark.parametrize("cap", ["0", "-5"])
def test_record_rejects_nonpositive_cap(tmp_path: Path, cap: str) -> None:
    root = make_project(tmp_path)
    p = ra(root, "record", "textkit", "--cap", cap, "--", sys.executable, "run_app.py")
    _clean_error(p, "argument --cap")
    assert not (root / ".refactor-anything").exists()


def test_record_unknown_function_is_an_error(tmp_path: Path) -> None:
    root = make_project(tmp_path)
    p = ra(root, "record", "textkit:slugfy", "--", sys.executable, "run_app.py")
    _clean_error(p, "no function matched textkit:slugfy")


@pytest.mark.parametrize("flags", [["--module", "nosuch"], ["--function", "nosuch"], ["--module", "nosuch", "--min", "50"]])
def test_strength_filter_matching_nothing_is_an_error(locked: Path, flags: list[str]) -> None:
    """A typo must not read as `0/0 mutants caught` with exit 0 (a green --min gate on nothing)."""
    _clean_error(ra(locked, "strength", *flags), "no mutants were run")
