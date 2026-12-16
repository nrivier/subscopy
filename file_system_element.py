import re
from abc import ABC, abstractmethod
from collections.abc import Callable
from pathlib import Path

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
        return SeasonEpisodeFilter().apply(self)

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

    def get_all_file_system_elements_with_filter(self, element_filter: FileSystemElementFilter) -> list[FileSystemElement]:
        return [FileSystemElement(item) for item in self.file_system_path.iterdir() if element_filter.apply(FileSystemElement(item))]

    def has_subs_directory(self) -> bool:
        subs_dir = self.file_system_path / "#subs"
        return subs_dir.is_dir()

    def get_subs_directory(self) -> DirectoryElement | None:
        subs_dir = self.file_system_path / "#subs"
        return DirectoryElement(subs_dir) if subs_dir.exists() and subs_dir.is_dir() else None

class FileSystemElementFilter(ABC):
    @abstractmethod
    def apply(self, file_system_element: FileSystemElement) -> bool:
        pass

def file_type_filter(file_types: list[str]) -> Callable[[FileSystemElement], bool]:
    return lambda file_system_element: file_system_element.file_system_path.suffix.lower() in file_types

class FileTypeFilter(FileSystemElementFilter):

    def __init__(self, file_types: list[str]):
        self.file_types = file_types

    def __eq__(self, value: object, /) -> bool:
        return self.file_types == value.file_types if isinstance(value, FileTypeFilter) else False

    def apply(self, file_system_element :FileSystemElement) -> bool:
        return file_system_element.file_system_path.suffix.lower() in self.file_types

def video_files_filter() -> Callable[[FileSystemElement], bool]:
    return file_type_filter(VIDEO_EXTENSIONS)

class VideoFileFilter(FileTypeFilter):
    def __init__(self) -> None:
        super().__init__(VIDEO_EXTENSIONS)

def subs_files_filter() -> Callable[[FileSystemElement], bool]:
    return file_type_filter(SUBS_EXTENSIONS)

class SubsFileFilter(FileTypeFilter):
    def __init__(self) -> None:
        super().__init__(SUBS_EXTENSIONS)

def preferred_subs_files_filter() -> Callable[[FileSystemElement], bool]:
    return file_type_filter(PREFERRED_SUBS_EXTENSIONS)

class PreferredSubsFileFilter(FileTypeFilter):
    def __init__(self) -> None:
        super().__init__(PREFERRED_SUBS_EXTENSIONS)

SEASON_EPISODE_RE = re.compile(r"s(\d+)e(\d+)", re.IGNORECASE)

def get_season_episode(file_system_element: FileSystemElement) -> tuple[int, int] | None:
    match = SEASON_EPISODE_RE.search(file_system_element.file_system_path.name)
    return (int(match[1]), int(match[2])) if match else None

def season_episode_filter() -> Callable[[FileSystemElement], bool]:
    return lambda file_system_element: bool(re.search(r"s\d+e\d+", file_system_element.file_system_path.name, re.IGNORECASE))

class SeasonEpisodeFilter(FileSystemElementFilter):
    def apply(self, file_system_element :FileSystemElement) -> bool:
        return bool(re.search(r"s\d+e\d+", file_system_element.file_system_path.name, re.IGNORECASE))


def specified_season_episode_filter(specific_season_episode: tuple[int,int]) -> Callable[[FileSystemElement, tuple[int,int]], bool]:
    return lambda file_system_element, season_episode: get_season_episode(file_system_element) == specific_season_episode

class SpecifiedSeasonEpisodeFilter(SeasonEpisodeFilter):
    def __init__(self, season_episode: tuple[int, int]):
        super().__init__()
        self.season_episode = season_episode

    def apply(self, file_system_element :FileSystemElement) -> bool:
       season_episode = get_season_episode(file_system_element)
       if season_episode:
           return season_episode == self.season_episode
       else:
           return False

def composite_filter(filters: list[Callable[[FileSystemElement], bool]]) -> Callable[[FileSystemElement], bool]:
    return lambda file_system_element: all(f(file_system_element) for f in filters)


class CompositeFilter(FileSystemElementFilter):
    def __init__(self, filters: list[FileSystemElementFilter]):
        self.filters = filters

    def apply(self, file_system_element :FileSystemElement) -> bool:
        return all(f.apply(file_system_element) for f in self.filters)