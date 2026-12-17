"""Tests for the command-line entry point, subscopy.py.

runpy.run_path runs the script as if you typed `python subscopy.py ...`,
so the code under `if __name__ == '__main__':` is executed.
"""

import runpy
import sys
from pathlib import Path

import pytest

SCRIPT = str(Path(__file__).parent.parent / "subscopy.py")


def run_script(monkeypatch: pytest.MonkeyPatch, *args: str) -> None:
    monkeypatch.setattr(sys, "argv", ["subscopy.py", *args])
    runpy.run_path(SCRIPT, run_name="__main__")


def test_folder_given_on_command_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "Show.S01E01.mkv").touch()
    (tmp_path / "#subs").mkdir()
    (tmp_path / "#subs" / "eng.S01E01.srt").write_text("hello")

    run_script(monkeypatch, str(tmp_path))

    assert (tmp_path / "Show.S01E01.srt").read_text() == "hello"


def test_no_arguments_uses_current_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "Show.S01E01.mkv").touch()
    (tmp_path / "#subs").mkdir()
    (tmp_path / "#subs" / "eng.S01E01.srt").write_text("hello")
    monkeypatch.chdir(tmp_path)

    run_script(monkeypatch)  # no folder argument

    assert (tmp_path / "Show.S01E01.srt").read_text() == "hello"


def test_missing_folder_does_not_crash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run_script(monkeypatch, str(tmp_path / "does-not-exist"))
