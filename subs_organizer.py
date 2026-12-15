import logging
import shutil
from pathlib import Path

from file_system_element import DirectoryElement, FileSystemElementFilter, SpecifiedSeasonEpisodeFilter, SubsFileFilter, \
    CompositeFilter, FileElement, SUBS_EXTENSIONS, PreferredSubsFileFilter, get_season_episode, VideoFileFilter, \
    FileSystemElement


def copy_subs_from_dir(from_dir: DirectoryElement, to_dir: DirectoryElement, season_episode: tuple[int, int] | None) -> bool:
    subs_copied: bool = False
    filters: list[FileSystemElementFilter] = [SubsFileFilter()]
    if season_episode is not None:
        filters.append(SpecifiedSeasonEpisodeFilter(season_episode))

    srt_files_list = from_dir.get_all_file_system_elements_with_filter(CompositeFilter(filters))
    for srt_file in srt_files_list:
        logging.info(f'Copying {srt_file}')
        shutil.copy2(srt_file.file_system_path, to_dir.file_system_path)
        subs_copied = True

    return subs_copied


def has_subs_for_mkv(mkv_file: FileElement) -> bool:
    mkv_dir = DirectoryElement(mkv_file.file_system_path.parent)
    stem = mkv_file.file_system_path.stem
    return any((mkv_dir.file_system_path / f"{stem}{ext}").is_file() for ext in SUBS_EXTENSIONS)


def rename_subs_for_mkv(mkv_file: FileElement, season_episode: tuple[int, int] | None) -> None:
    if has_subs_for_mkv(mkv_file):
        logging.info(f"Subs already exist for file {mkv_file}")
        return
    mkv_dir = DirectoryElement(mkv_file.file_system_path.parent)
    filters: list[FileSystemElementFilter] = [PreferredSubsFileFilter()]
    if season_episode is not None:
        filters.append(SpecifiedSeasonEpisodeFilter(season_episode))

    srt_files_list = mkv_dir.get_all_file_system_elements_with_filter(CompositeFilter(filters))
    if not srt_files_list and season_episode is not None:
        filters.remove(PreferredSubsFileFilter())
        filters.append(SubsFileFilter())
        srt_files_list = mkv_dir.get_all_file_system_elements_with_filter(CompositeFilter(filters))

    if not srt_files_list:
        logging.info (f"No subs found for file {mkv_file}")
        return

    srt_file = srt_files_list[0]
    destination_file_path = mkv_dir.file_system_path / f"{mkv_file.file_system_path.stem}{srt_file.file_system_path.suffix}"
    logging.info(f'Using {srt_file}')
    shutil.copy2(srt_file.file_system_path, destination_file_path)


class SubsOrganizer:
    def __init__(self, str_path: str):
        self.str_path = str_path
        self.work_dir = DirectoryElement(Path(str_path))

    def handle_dir_by_str(self) -> None:
        self.handle_dir(self.work_dir)

    def handle_dir(self, folder: DirectoryElement) -> None:
        video_filter = VideoFileFilter()
        video_files = [p for p in folder.file_system_path.rglob("*")
                       if p.is_file() and video_filter.apply(FileSystemElement(p))]
        for video_file in video_files:
            self.handle_mkv_file(FileElement(video_file))

    def handle_mkv_file(self, mkv_file: FileElement) -> None:
        logging.info("-------------------------------------------------------------------------------------------")
        logging.info(f"File: {mkv_file}")
        logging.info(f"Directory: {mkv_file.file_system_path.parent}")
        mkv_dir = DirectoryElement(mkv_file.file_system_path.parent)
        season_episode = get_season_episode(mkv_file)
        subs_copied: bool = False
        for d in [mkv_file.file_system_path.parent, *mkv_file.file_system_path.parents]:
            if not d.is_relative_to(self.work_dir.file_system_path):
                break
            d_dir_element = DirectoryElement(d)
            subs_dir = d_dir_element.get_subs_directory()
            if subs_dir is not None:
                subs_copied = copy_subs_from_dir(subs_dir, mkv_dir, season_episode) or subs_copied
            if mkv_file.file_system_path.parent != d:
                subs_copied = copy_subs_from_dir(d_dir_element, mkv_dir, season_episode) or subs_copied

        rename_subs_for_mkv(mkv_file, season_episode)
        logging.info("-------------------------------------------------------------------------------------------")




