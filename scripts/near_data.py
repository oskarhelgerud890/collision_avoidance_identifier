import pandas as pd
import numpy as np
import time
import multiprocessing as mp
import scripts.utility_scripts.mapData as mpda
import os
from math import radians, cos, sin, asin, sqrt, pi
from pathlib import Path
import sys
import psutil

def generateNear(name, end, max_dcpa, dcpa_hourly_batch):
    mpda.MapData(name = name, generate = True, end=end, max_dcpa=max_dcpa, dcpa_hourly_batch=dcpa_hourly_batch)

def main(filename, run_params, specific_month, dcpa_hourly_batch = False):
    script_path = Path(__file__).resolve()
    grandparent_folder = (script_path.parent).parent
    outer_directory = grandparent_folder / "Data" / "Processing_files" / "AIS_data_docked_vessels_removed" / filename

    AIS_dirs = [d for d in outer_directory.iterdir() if d.is_dir()]

    if specific_month != None:
        AIS_dirs = [d for d in AIS_dirs if d.name == specific_month]

    proc = []
    file_nr = 0

    for ais_directory in AIS_dirs:
        posdata_files = [f for f in os.listdir(ais_directory) if 'posData' in f]
        total_files = len(posdata_files)*len(AIS_dirs)

        ends = [posdata_files[i].split("_")[-1].split(".")[0] for i in range(len(posdata_files))] # Extract the end of the file name (day)
        for i in range(len(posdata_files)):
            day = str(i)
            end = ends[i]
            all_files_exist = False
            if dcpa_hourly_batch:
                all_files_exist = all(os.path.isfile(ais_directory / f"hourlyNearData_{ends[i]}" / f'nearData_{ends[i]}_{hour}.csv') for hour in range(24))
            else:
                all_files_exist = os.path.isfile(ais_directory / f'nearData_{end}.csv')

            if (not all_files_exist):
                p = mp.Process(target = generateNear, args = (str(ais_directory), end, run_params["max_dcpa"], dcpa_hourly_batch) )
                p.start()
                proc.append(p)

                file_nr += 1
                sys.stdout.flush()
                sys.stdout.write(
                    "Generating nearData. Working file %s/%s - children working %s        \r" % (file_nr, total_files, len(proc))) # Suboptimal?
                while psutil.cpu_percent() > 80 or len(proc) > 4:
                    for ps in proc:
                        ps.join(timeout = 0)
                        if not ps.is_alive():
                            proc.remove(ps)
                    time.sleep(1)

    while len(mp.active_children()) > 0:
        pass
    sys.stdout.flush()

