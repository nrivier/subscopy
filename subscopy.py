import logging
import os
import sys
from pathlib import Path

from subs_organizer import SubsOrganizer

logging.basicConfig(
    level=logging.DEBUG, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
#        logging.FileHandler("app.log", encoding="utf-8"),  # Writes to a file
        logging.StreamHandler(),  # Prints to the console
    ],
)
if __name__ == '__main__':
    logging.info("Subtitles copy utility starting")
    work_dir_str = sys.argv[1]
    logging.info("Command line arguments: %s" ,  sys.argv)
    if len(sys.argv)  == 2:
        work_dir_str = sys.argv[1]
    else:
        work_dir_str = os.getcwd()

    if Path(work_dir_str).is_dir():
        SubsOrganizer(work_dir_str).handle_dir_by_str()
    logging.info("===Completed!===")


