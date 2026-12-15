"""Unit tests for file_system_element.py: classes, filters and season/episode parsing."""

from pathlib import Path

import pytest

from file_system_element import (
    CompositeFilter,
    DirectoryElement,
    FileElement,
    FileSystemElement,
    VideoFile,
    PreferredSubsFileFilter,
    SeasonEpisodeFilter,
    SpecifiedSeasonEpisodeFilter,
    SubsFile,
    SubsFileFilter,
    VideoFileFilter,
    get_season_episode,
)


def element(name: str) -> FileSystemElement:
    """A FileSystemElement for a name. The file does not need to exist."""
    return FileSystemElement(Path(name))


# --- Season / episode parsing ------------------------------------------------


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Show.S01E02.mkv", (1, 2)),
        ("show.s01e02.srt", (1, 2)),
        ("Show.s1e2.mkv", (1, 2)),
        ("Show.S10E105.1080p.mkv", (10, 105)),
        ("Show - S02E07 - Title.mkv", (2, 7)),
        ("Movie.2020.1080p.mkv", None),
        ("English.srt", None),
    ],
)
def test_get_season_episode(name: str, expected: tuple[int, int] | None) -> None:
    assert get_season_episode(element(name)) == expected


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Show.S01E02.mkv", True),
        ("Movie.2020.mkv", False),
    ],
)
def test_has_season_episode(name: str, expected: bool) -> None:
    assert element(name).has_season_episode() is expected
    assert SeasonEpisodeFilter().apply(element(name)) is expected


# --- File type filters -------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "is_subs", "is_preferred", "is_video"),
    [
        ("a.srt", True, True, False),
        ("a.SRT", True, True, False),  # upper-case extension still counts
        ("a.sup", True, False, False),
        ("a.sub", True, False, False),
        ("a.idx", True, False, False),
        ("a.mkv", False, False, True),
        ("a.MKV", False, False, True),
        ("a.txt", False, False, False),
        ("srt", False, False, False),  # no extension at all
    ],
)
def test_file_type_filters(
    name: str, is_subs: bool, is_preferred: bool, is_video: bool
) -> None:
    e = element(name)
    assert SubsFileFilter().apply(e) is is_subs
    assert PreferredSubsFileFilter().apply(e) is is_preferred
    assert VideoFileFilter().apply(e) is is_video


def test_file_type_filters_compare_by_extensions() -> None:
    # SubsOrganizer.rename_subs_for_mkv relies on this: filters.remove(PreferredSubsFileFilter())
    assert PreferredSubsFileFilter() == PreferredSubsFileFilter()
    assert PreferredSubsFileFilter() != SubsFileFilter()

    filters = [PreferredSubsFileFilter(), SeasonEpisodeFilter()]
    filters.remove(PreferredSubsFileFilter())  # must not raise ValueError
    assert len(filters) == 1


@pytest.mark.parametrize(
    ("name", "wanted", "expected"),
    [
        ("Show.S01E02.srt", (1, 2), True),
        ("Show.s1e2.srt", (1, 2), True),  # leading zeros don't matter
        ("Show.S01E03.srt", (1, 2), False),
        ("Show.S02E02.srt", (1, 2), False),
        ("English.srt", (1, 2), False),
    ],
)
def test_specified_season_episode_filter(
    name: str, wanted: tuple[int, int], expected: bool
) -> None:
    assert SpecifiedSeasonEpisodeFilter(wanted).apply(element(name)) is expected


def test_composite_filter_needs_all_filters_to_match() -> None:
    f = CompositeFilter([SubsFileFilter(), SpecifiedSeasonEpisodeFilter((1, 2))])
    assert f.apply(element("Show.S01E02.srt"))
    assert not f.apply(element("Show.S01E02.mkv"))  # right episode, wrong type
    assert not f.apply(element("Show.S01E03.srt"))  # right type, wrong episode


def test_empty_composite_filter_matches_everything() -> None:
    assert CompositeFilter([]).apply(element("anything.xyz"))


# --- File and directory classes ----------------------------------------------


def test_file_element_accepts_existing_file(tmp_path: Path) -> None:
    f = tmp_path / "a.mkv"
    f.touch()
    assert FileElement(f).file_system_path == f


def test_file_element_rejects_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        FileElement(tmp_path / "missing.mkv")


def test_file_element_rejects_directory(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        FileElement(tmp_path)


def test_directory_element_rejects_file(tmp_path: Path) -> None:
    f = tmp_path / "a.mkv"
    f.touch()
    with pytest.raises(FileNotFoundError):
        DirectoryElement(f)


def test_subs_file_checks_extension(tmp_path: Path) -> None:
    good = tmp_path / "a.SRT"
    bad = tmp_path / "a.txt"
    good.touch()
    bad.touch()
    SubsFile(good)  # no error
    with pytest.raises(ValueError):
        SubsFile(bad)


def test_mkv_file_checks_extension(tmp_path: Path) -> None:
    good = tmp_path / "a.mkv"
    bad = tmp_path / "a.avi"
    good.touch()
    bad.touch()
    VideoFile(good)  # no error
    with pytest.raises(ValueError):
        VideoFile(bad)


def test_get_subs_directory(tmp_path: Path) -> None:
    folder = DirectoryElement(tmp_path)
    assert folder.get_subs_directory() is None
    assert not folder.has_subs_directory()

    (tmp_path / "#subs").mkdir()
    subs = folder.get_subs_directory()
    assert subs is not None
    assert subs.file_system_path == tmp_path / "#subs"
    assert folder.has_subs_directory()


def test_get_subs_directory_ignores_a_file_named_subs(tmp_path: Path) -> None:
    (tmp_path / "#subs").touch()  # a file, not a folder
    assert DirectoryElement(tmp_path).get_subs_directory() is None


def test_get_all_file_system_elements_with_filter(tmp_path: Path) -> None:
    for name in ["a.srt", "b.sup", "c.mkv", "d.txt"]:
        (tmp_path / name).touch()
    found = DirectoryElement(tmp_path).get_all_file_system_elements_with_filter(
        SubsFileFilter()
    )
    assert sorted(e.file_system_path.name for e in found) == ["a.srt", "b.sup"]


def test_str_and_repr(tmp_path: Path) -> None:
    e = FileSystemElement(tmp_path / "a.mkv")
    assert str(e) == str((tmp_path / "a.mkv").resolve())
    assert repr(e).startswith("FileSystemElement(")
