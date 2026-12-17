"""End-to-end tests: build a small fake video folder, run subscopy on it,
and check which subtitle files end up next to each .mkv file."""

import logging
from collections.abc import Callable
from pathlib import Path

import pytest

from subs_organizer import SubsOrganizer

MakeFiles = Callable[..., list[Path]]
Run = Callable[[Path], None]


def files_in(folder: Path) -> set[str]:
    """Names of the files (not folders) directly inside a folder."""
    return {p.name for p in folder.iterdir() if p.is_file()}


def test_subs_folder_next_to_mkv(
    tmp_path: Path, make_files: MakeFiles, run_subscopy: Run
) -> None:
    make_files("Show.S01E01.mkv", "#subs/eng.S01E01.srt")

    run_subscopy(tmp_path)

    # Copied in from #subs, then copied again under the video's name.
    assert files_in(tmp_path) == {
        "Show.S01E01.mkv",
        "eng.S01E01.srt",
        "Show.S01E01.srt",
    }
    assert (tmp_path / "Show.S01E01.srt").read_text() == "eng.S01E01.srt"


def test_only_matching_episode_is_copied(
    tmp_path: Path, make_files: MakeFiles, run_subscopy: Run
) -> None:
    make_files(
        "Show/Season 1/Show.S01E02.1080p.mkv",
        "Show/#subs/eng.S01E01.srt",
        "Show/#subs/eng.S01E02.srt",
        "Show/#subs/eng.S02E02.srt",
    )

    run_subscopy(tmp_path)

    season = tmp_path / "Show/Season 1"
    assert files_in(season) == {
        "Show.S01E02.1080p.mkv",
        "eng.S01E02.srt",
        "Show.S01E02.1080p.srt",
    }
    assert (season / "Show.S01E02.1080p.srt").read_text() == "eng.S01E02.srt"


def test_subs_loose_in_parent_folder_are_used(
    tmp_path: Path, make_files: MakeFiles, run_subscopy: Run
) -> None:
    make_files("Season 1/Show.S01E03.mkv", "Show.S01E03.eng.srt")

    run_subscopy(tmp_path)

    assert (tmp_path / "Season 1/Show.S01E03.srt").read_text() == "Show.S01E03.eng.srt"


def test_each_episode_gets_its_own_subs(
    tmp_path: Path, make_files: MakeFiles, run_subscopy: Run
) -> None:
    make_files(
        "Show.S01E01.mkv",
        "Show.S01E02.mkv",
        "#subs/eng.S01E01.srt",
        "#subs/eng.S01E02.srt",
    )

    run_subscopy(tmp_path)

    assert (tmp_path / "Show.S01E01.srt").read_text() == "eng.S01E01.srt"
    assert (tmp_path / "Show.S01E02.srt").read_text() == "eng.S01E02.srt"


def test_existing_subs_are_not_overwritten(
    tmp_path: Path, make_files: MakeFiles, run_subscopy: Run
) -> None:
    make_files("Show.S01E01.mkv", "#subs/eng.S01E01.srt")
    (tmp_path / "Show.S01E01.srt").write_text("my own subtitles")

    run_subscopy(tmp_path)

    assert (tmp_path / "Show.S01E01.srt").read_text() == "my own subtitles"


def test_existing_non_srt_subs_count_too(
    tmp_path: Path, make_files: MakeFiles, run_subscopy: Run
) -> None:
    make_files("Show.S01E01.mkv", "Show.S01E01.sup", "#subs/eng.S01E01.srt")

    run_subscopy(tmp_path)

    assert not (tmp_path / "Show.S01E01.srt").exists()


def test_srt_is_preferred_over_other_formats(
    tmp_path: Path, make_files: MakeFiles, run_subscopy: Run
) -> None:
    make_files("Show.S01E01.mkv", "#subs/eng.S01E01.sup", "#subs/eng.S01E01.srt")

    run_subscopy(tmp_path)

    assert (tmp_path / "Show.S01E01.srt").exists()
    assert not (tmp_path / "Show.S01E01.sup").exists()


def test_falls_back_to_other_formats(
    tmp_path: Path, make_files: MakeFiles, run_subscopy: Run
) -> None:
    make_files("Show.S01E01.mkv", "#subs/eng.S01E01.sup")

    run_subscopy(tmp_path)

    assert (tmp_path / "Show.S01E01.sup").read_text() == "eng.S01E01.sup"


def test_movie_without_season_episode(
    tmp_path: Path, make_files: MakeFiles, run_subscopy: Run
) -> None:
    make_files("Movie (2020)/Movie.2020.1080p.mkv", "Movie (2020)/#subs/English.srt")

    run_subscopy(tmp_path)

    movie = tmp_path / "Movie (2020)"
    assert (movie / "Movie.2020.1080p.srt").read_text() == "English.srt"


def test_does_not_look_above_the_work_folder(
    tmp_path: Path, make_files: MakeFiles, run_subscopy: Run
) -> None:
    make_files("work/Show.S01E01.mkv", "#subs/eng.S01E01.srt", "Show.S01E01.srt")

    run_subscopy(tmp_path / "work")

    assert files_in(tmp_path / "work") == {"Show.S01E01.mkv"}


def test_no_subs_anywhere(
    tmp_path: Path,
    make_files: MakeFiles,
    run_subscopy: Run,
    caplog: pytest.LogCaptureFixture,
) -> None:
    make_files("Show.S01E01.mkv", "notes.txt")

    with caplog.at_level(logging.INFO):
        run_subscopy(tmp_path)

    assert files_in(tmp_path) == {"Show.S01E01.mkv", "notes.txt"}
    assert "No subs found" in caplog.text


def test_movie_with_no_subs(
    tmp_path: Path, make_files: MakeFiles, run_subscopy: Run
) -> None:
    # No season/episode in the name, and nothing to copy: must not crash.
    make_files("Movie.2020.mkv")

    run_subscopy(tmp_path)

    assert files_in(tmp_path) == {"Movie.2020.mkv"}


def test_other_files_in_subs_folder_are_ignored(
    tmp_path: Path, make_files: MakeFiles, run_subscopy: Run
) -> None:
    make_files("Show.S01E01.mkv", "#subs/readme.txt", "#subs/cover.jpg")

    run_subscopy(tmp_path)

    assert files_in(tmp_path) == {"Show.S01E01.mkv"}


def test_running_twice_changes_nothing(
    tmp_path: Path, make_files: MakeFiles, run_subscopy: Run
) -> None:
    make_files("Show/Season 1/Show.S01E01.mkv", "Show/#subs/eng.S01E01.srt")

    run_subscopy(tmp_path)
    after_first = files_in(tmp_path / "Show/Season 1")
    run_subscopy(tmp_path)

    assert files_in(tmp_path / "Show/Season 1") == after_first


def test_subs_in_a_sibling_folder_are_not_used(
    tmp_path: Path, make_files: MakeFiles, run_subscopy: Run
) -> None:
    # Only the video's own folder and the folders above it are searched.
    make_files("Season 1/Show.S01E01.mkv", "Season 2/#subs/eng.S01E01.srt")

    run_subscopy(tmp_path)

    assert files_in(tmp_path / "Season 1") == {"Show.S01E01.mkv"}


def test_folder_named_like_the_work_folders_parent(
    tmp_path: Path, make_files: MakeFiles, run_subscopy: Run
) -> None:
    # Regression test: the old loop compared folder *names*, so a folder
    # called "TV" inside the work folder "TV/Shows" stopped the walk early.
    make_files(
        "TV/Shows/TV/Season 1/Show.S01E01.mkv",
        "TV/Shows/#subs/eng.S01E01.srt",
    )

    run_subscopy(tmp_path / "TV" / "Shows")

    season = tmp_path / "TV/Shows/TV/Season 1"
    assert (season / "Show.S01E01.srt").read_text() == "eng.S01E01.srt"


def test_upper_case_extensions(
    tmp_path: Path, make_files: MakeFiles, run_subscopy: Run
) -> None:
    make_files("Show.S01E01.MKV", "#subs/eng.S01E01.SRT")

    run_subscopy(tmp_path)

    assert (tmp_path / "Show.S01E01.SRT").read_text() == "eng.S01E01.SRT"


# --- Bad input ---------------------------------------------------------------


def test_missing_work_folder_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        SubsOrganizer(str(tmp_path / "does-not-exist"))


def test_file_instead_of_folder_raises(tmp_path: Path) -> None:
    video = tmp_path / "Show.S01E01.mkv"
    video.touch()
    with pytest.raises(FileNotFoundError):
        SubsOrganizer(str(video))


# --- Several matching subs -----------------------------------------------------


def test_choice_between_several_subs_is_predictable(
    tmp_path: Path, make_files: MakeFiles, run_subscopy: Run
) -> None:
    make_files(
        "Show.S01E01.mkv",
        "#subs/b.S01E01.srt",
        "#subs/a.S01E01.srt",
        "#subs/c.S01E01.srt",
    )

    run_subscopy(tmp_path)

    assert (tmp_path / "Show.S01E01.srt").read_text() == "a.S01E01.srt"
