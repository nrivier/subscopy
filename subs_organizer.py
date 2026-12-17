import logging
import shutil
from pathlib import Path

logger = logging.getLogger(__name__)

from file_system_element import (
    SeasonEpisode,
    DirectoryElement,
    FileElement,
    SUBS_EXTENSIONS,
    get_season_episode,
    FileSystemElement,
    generate_video_files_filter,
    generate_subs_files_filter,
    subs_files_filter,
    generate_specified_season_episode_filter,
    season_episode_filter,
    generate_composite_filter,
    generate_preferred_subs_files_filter,
    preferred_subs_files_filter,
    Filter,
    is_video_file)


def copy_subs_from_dir(from_dir: DirectoryElement, to_dir: DirectoryElement, season_episode: SeasonEpisode | None) -> bool:
    subs_copied: bool = False
    filters: list[Filter] = [subs_files_filter]
    if season_episode is not None:
        filters.append(generate_specified_season_episode_filter(season_episode))

    srt_files_list = from_dir.get_all_file_system_elements_with_filter(generate_composite_filter(filters))
    for srt_file in srt_files_list:
        logger.info('Copying %s', srt_file)
        shutil.copy2(srt_file.file_system_path, to_dir.file_system_path)
        subs_copied = True

    return subs_copied


def has_subs_for_mkv(mkv_file: FileElement) -> bool:
    mkv_dir = DirectoryElement(mkv_file.file_system_path.parent)
    stem = mkv_file.file_system_path.stem
    return any((mkv_dir.file_system_path / f"{stem}{ext}").is_file() for ext in SUBS_EXTENSIONS)


def choose_subs_file_for_mkv(mkv_file: FileElement, season_episode: SeasonEpisode | None) -> None:
    if has_subs_for_mkv(mkv_file):
        logger.info("Subs already exist for file %s",mkv_file)
        return
    mkv_dir = DirectoryElement(mkv_file.file_system_path.parent)
    filters: list[Filter] = [preferred_subs_files_filter]
    if season_episode is not None:
        filters.append(generate_specified_season_episode_filter(season_episode))

    srt_files_list = mkv_dir.get_all_file_system_elements_with_filter(generate_composite_filter(filters))
    if not srt_files_list and season_episode is not None:
        filters.remove(preferred_subs_files_filter)
        filters.append(subs_files_filter)
        srt_files_list = mkv_dir.get_all_file_system_elements_with_filter(generate_composite_filter(filters))

    if not srt_files_list:
        logger.info ("No subs found for file %s", mkv_file)
        return

    # iterdir() order isn't guaranteed, so pick the first by name
    srt_file = min(srt_files_list, key=lambda element: element.file_system_path.name)
    destination_file_path = mkv_dir.file_system_path / f"{mkv_file.file_system_path.stem}{srt_file.file_system_path.suffix}"
    logger.info('Using %s', srt_file)
    shutil.copy2(srt_file.file_system_path, destination_file_path)


class SubsOrganizer:
    def __init__(self, str_path: str):
        self.work_dir = DirectoryElement(Path(str_path))

    def run(self) -> None:
        self.handle_dir(self.work_dir)

    def handle_dir(self, folder: DirectoryElement) -> None:
        video_files = [p for p in folder.file_system_path.rglob("*")
                       if p.is_file() and is_video_file(FileSystemElement(p))]
        for video_file in video_files:
            self.handle_mkv_file(FileElement(video_file))

    def handle_mkv_file(self, mkv_file: FileElement) -> None:
        logger.info("-------------------------------------------------------------------------------------------")
        logger.info("File: %s", mkv_file)
        logger.info("Directory: %s",mkv_file.file_system_path.parent)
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

        if not(subs_copied):
            logger.info("No subs found for file %s",mkv_file)

        choose_subs_file_for_mkv(mkv_file, season_episode)
        logger.info("-------------------------------------------------------------------------------------------")




