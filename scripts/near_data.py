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

# def distance(lon1, lat1, lon2, lat2):
#     p = pi/180
#     try:
#         a = 0.5 - cos((lat2-lat1)*p)/2 + cos(lat1*p) * cos(lat2*p) * (1-cos((lon2-lon1)*p))/2
#         return 12742 * asin(sqrt(a)) * 1000 #2*R*asin...
#     except:
#         return 999999

# def writeClean(name):
#     df = pd.read_csv(name + '.csv', sep = ';', dtype = {'source': 'category', \
#                         'message_nr': 'int8', 'lon': 'float64', 'lat': 'float64', 'sog': 'float16', \
#                         'cog': 'float16', 'true_heading': 'int16', 'nav_status': 'int8'}, \
#                         parse_dates = ['date_time_utc'], infer_datetime_format = True)
#     print("-------------------------------------------------------------------Read file:", name)
#     accMeter = 20
#     tim = time.time()
#     tim_tot = time.time()

#     df = df[['mmsi', 'lon', 'lat', 'date_time_utc', 'sog']]
#     df.sort_values(by=['mmsi', 'date_time_utc'])

#     for i in [0,1]*20:
#         l = len(df)
#         df['relation'], df['lon_est'], df['lat_est'] = 0, 0, 0
#         df.loc[i::2,'relation'] = (df.loc[i::2,'date_time_utc'] - df.shift(-1).loc[i::2,'date_time_utc']).apply(lambda x: x.total_seconds()) \
#                 / (df.shift(1).loc[i::2,'date_time_utc'] - df.shift(-1).loc[i::2, 'date_time_utc']).apply(lambda x: x.total_seconds())

#         df.loc[i::2, 'lon_est'] = (df.shift(1).loc[i::2,'lon'] - df.shift(-1).loc[i::2,'lon'])*df.loc[i::2,'relation']+df.shift(-1).loc[i::2,'lon']
#         df.loc[i::2, 'lat_est'] = (df.shift(1).loc[i::2,'lat'] - df.shift(-1).loc[i::2,'lat'])*df.loc[i::2,'relation']+df.shift(-1).loc[i::2,'lat']

#         df['dis'] = 20
#         df.loc[i::2,'dis'] = df.loc[i::2].apply(lambda x: distance(x['lon'], x['lat'], x['lon_est'], x['lat_est']), axis = 1)
#         df.iloc[0, df.columns.get_loc('dis')], df.iloc[-1, df.columns.get_loc('dis')] = 20, 20
#         df = df.loc[df['dis'] >= 20].reset_index(drop=True)
#         if len(df) == l:
#             break


#     try:
#         os.mkdir(name)
#     except OSError:
#         print ("Creation of the directory %s failed" % name)
#     else:
#         print ("Successfully created the directory %s " % name)

#     df = df.drop(['relation', 'lon_est', 'lat_est', 'dis'], axis = 1)
#     df.to_csv(name + '/posDataP.csv', sep = ';')
#     #df = pd.read_csv(name + '_shipdata.csv', sep = ';')
#     #df.to_csv(name + '/shipData.csv')

#     tim_tot = time.time() - tim_tot
#     print("Total time:", tim_tot)

def generateNear(name, end, max_dcpa):
    mpda.MapData(name = name, generate = True, end=end, max_dcpa=max_dcpa)

def main(filename, run_params):
    script_path = Path(__file__).resolve()
    grandparent_folder = (script_path.parent).parent
    outer_directory = grandparent_folder / "Data" / "Processing_files" / "AIS_data_docked_vessels_removed" / filename

    directories = []
    for (dirpath, dirnames, filenames) in os.walk(outer_directory):
        directories.extend(dirnames)     
        break

    proc = []
    file_nr = 0
    for month_nr ,dr in enumerate(directories):
        ais_directory = outer_directory / (dr)

        posdata_files = [f for f in os.listdir(ais_directory) if 'posData' in f]
        total_files = len(posdata_files)*len(directories)

        ends = [posdata_files[i].split("_")[-1].split(".")[0] for i in range(len(posdata_files))] # Extract the end of the file name
        for i in range(len(posdata_files)):
            day = str(i)
            end = ends[i]
            
            if not os.path.isfile(ais_directory / f'nearData_{end}.csv'):
                p = mp.Process(target = generateNear, args = (str(ais_directory), end, run_params["max_dcpa"]) )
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

