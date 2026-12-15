import os
import sys
from pathlib import Path

from subs_organizer import SubsOrganizer

if __name__ == '__main__':
    print("The command line arguments are as follows:" ,  sys.argv)
    if len(sys.argv)  == 2:
        work_dir_str = sys.argv[1]
    else:
        work_dir_str = os.getcwd()

    if Path(work_dir_str).is_dir():
        SubsOrganizer(work_dir_str).handle_dir_by_str()
    print("===Completed!===")


