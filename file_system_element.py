import logging
import re
from collections.abc import Callable
from pathlib import Path

logger = logging.getLogger(__name__)

SeasonEpisode = tuple[int, int]
PREFERRED_SUBS_EXTENSIONS = [".srt"]
SUBS_EXTENSIONS = [*PREFERRED_SUBS_EXTENSIONS,  ".sup", ".sub", ".idx"]
VIDEO_EXTENSIONS = [".mkv"]

class FileSystemElement:
    def __init__(self, path :Path):
        self.file_system_path = path

    def __str__(self) -> str:
        return str(self.file_system_path.resolve())

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.file_system_path!r})"

    def has_season_episode(self) -> bool:
        return season_episode_filter(self)

Filter = Callable[[FileSystemElement], bool]

class FileElement(FileSystemElement):
    def __init__(self, path :Path):
        super().__init__(path)
        if not path.is_file():
            raise FileNotFoundError(f"File does not exist or is a directory: {path}")


class SubsFile(FileElement):
    def __init__(self, path :Path):
        super().__init__(path)

        if path.suffix.lower() not in SUBS_EXTENSIONS:
            raise ValueError(f"Invalid file type '{path.suffix}'. Expected a subtitle file")

class VideoFile(FileElement):
    def __init__(self, path :Path):
        super().__init__(path)

        if path.suffix.lower() not in  VIDEO_EXTENSIONS:
            raise ValueError(f"Invalid file type '{path.suffix}'. Expected files with following extensions: {VIDEO_EXTENSIONS}")

class DirectoryElement(FileSystemElement):
    def __init__(self, path :Path):
        super().__init__(path)
        if not path.is_dir():
            raise FileNotFoundError(f"Directory does not exist or is a file: {path}")

    def get_all_file_system_elements(self) -> list[FileSystemElement]:
        return [FileSystemElement(item) for item in self.file_system_path.iterdir() if item.is_file()]

    def get_all_file_system_elements_with_filter(self, element_filter: Filter) -> list[FileSystemElement]:
        return [FileSystemElement(item) for item in self.file_system_path.iterdir() if element_filter(FileSystemElement(item))]

    def has_subs_directory(self) -> bool:
        subs_dir = self.file_system_path / "#subs"
        return subs_dir.is_dir()

    def get_subs_directory(self) -> DirectoryElement | None:
        subs_dir = self.file_system_path / "#subs"
        return DirectoryElement(subs_dir) if subs_dir.is_dir() else None

def generate_file_type_filter(file_types: list[str]) -> Filter:
    return lambda file_system_element: file_system_element.file_system_path.suffix.lower() in file_types

def generate_video_files_filter() -> Filter:
    return generate_file_type_filter(VIDEO_EXTENSIONS)

video_files_filter = generate_video_files_filter()

def generate_subs_files_filter() -> Filter:
    return generate_file_type_filter(SUBS_EXTENSIONS)

subs_files_filter = generate_subs_files_filter()

def is_video_file(file_system_element: FileSystemElement) -> bool:
    return video_files_filter(file_system_element)

def generate_preferred_subs_files_filter() -> Filter:
    return generate_file_type_filter(PREFERRED_SUBS_EXTENSIONS)

preferred_subs_files_filter = generate_preferred_subs_files_filter()

def is_preferred_subs_files_filter(file_system_element: FileSystemElement) -> bool:
    return preferred_subs_files_filter(file_system_element)

SEASON_EPISODE_RE = re.compile(r"s(\d+)e(\d+)", re.IGNORECASE)

def get_season_episode(file_system_element: FileSystemElement) -> SeasonEpisode | None:
    match = SEASON_EPISODE_RE.search(file_system_element.file_system_path.name)
    return (int(match[1]), int(match[2])) if match else None

def generate_season_episode_filter() -> Filter:
    return lambda file_system_element: get_season_episode(file_system_element) is not None

season_episode_filter = generate_season_episode_filter()

def is_containing_season_episode(file_system_element: FileSystemElement) -> bool:
    return season_episode_filter(file_system_element)

def generate_specified_season_episode_filter(season_episode: tuple[int,int]) -> Filter:
    return lambda file_system_element: get_season_episode(file_system_element) == season_episode

def is_specified_season_episode(file_system_element: FileSystemElement, season_episode: SeasonEpisode) -> bool:
    return generate_specified_season_episode_filter(season_episode)(file_system_element)

def generate_composite_filter(filters: list[Filter]) -> Filter:
    return lambda file_system_element: all(f(file_system_element) for f in filters)

