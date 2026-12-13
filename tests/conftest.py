"""Shared helpers for the subscopy tests.

Every test gets its own empty temporary folder (pytest's ``tmp_path``),
so your real video folders are never touched.
"""

from collections.abc import Callable
from pathlib import Path

import pytest

from SubsOrganizer import SubsOrganizer


@pytest.fixture
def make_files(tmp_path: Path) -> Callable[..., list[Path]]:
    """Create files (and their folders) under tmp_path.

    Example:
        make_files("Show/Season 1/Show.S01E01.mkv", "Show/#subs/eng.S01E01.srt")

    Each file's content is its own name, so a test can tell which
    subtitle file was copied where.
    """

    def _make(*relative_paths: str) -> list[Path]:
        created = []
        for rel in relative_paths:
            path = tmp_path / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(path.name)
            created.append(path)
        return created

    return _make


@pytest.fixture
def run_subscopy() -> Callable[[Path], None]:
    """Run subscopy on a folder, the same way subscopy.py does."""

    def _run(work_dir: Path) -> None:
        SubsOrganizer(str(work_dir)).handle_dir_by_str(str(work_dir))

    return _run
