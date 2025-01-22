import pandas as pd
import os
import zipfile
import time
from scripts.utility_scripts.funcs import *
from math import radians, cos, sin, asin, sqrt, pi
from pathlib import Path

import warnings
warnings.filterwarnings("ignore")


def distance(lon1, lat1, lon2, lat2):
    p = pi/180
    try:
        a = 0.5 - cos((lat2-lat1)*p)/2 + cos(lat1*p) * cos(lat2*p) * (1-cos((lon2-lon1)*p))/2
        return 12742 * asin(sqrt(a)) * 1000 #2*R*asin...
    except:
        return 999999

# def counter(cnt):
#     global count
#     if cnt == 1:
#         count = 1

#     if cnt == -1:
#         count += 1
        
#     return count

def some_algo(df):
    accMeter = 20

    df = df[['mmsi', 'lon', 'lat', 'date_time_utc', 'sog']]
    df.sort_values(by=['mmsi', 'date_time_utc'])

    for i in [0,1]*20:
        l = len(df)
        df['relation'], df['lon_est'], df['lat_est'] = 0, 0, 0
        df.loc[i::2,'relation'] = (df.loc[i::2,'date_time_utc'] - df.shift(-1).loc[i::2,'date_time_utc']).apply(lambda x: x.total_seconds()) \
                / (df.shift(1).loc[i::2,'date_time_utc'] - df.shift(-1).loc[i::2, 'date_time_utc']).apply(lambda x: x.total_seconds())

        df.loc[i::2, 'lon_est'] = (df.shift(1).loc[i::2,'lon'] - df.shift(-1).loc[i::2,'lon'])*df.loc[i::2,'relation']+df.shift(-1).loc[i::2,'lon']
        df.loc[i::2, 'lat_est'] = (df.shift(1).loc[i::2,'lat'] - df.shift(-1).loc[i::2,'lat'])*df.loc[i::2,'relation']+df.shift(-1).loc[i::2,'lat']

        df['dis'] = 20
        df.loc[i::2,'dis'] = df.loc[i::2].apply(lambda x: distance(x['lon'], x['lat'], x['lon_est'], x['lat_est']), axis = 1)
        df.iloc[0, df.columns.get_loc('dis')], df.iloc[-1, df.columns.get_loc('dis')] = 20, 20
        df = df.loc[df['dis'] >= 20].reset_index(drop=True)
        if len(df) == l:
            break

    df = df[['mmsi', 'lon', 'lat', 'date_time_utc', 'sog']]
    return df



def main(filename):
    dirs = []
    script_path = Path(__file__).resolve()
    grandparent_folder = (script_path.parent).parent
    outer_path = grandparent_folder / "Data" / "Processing_files" / "AIS_data_docked_vessels_removed" / filename

    # Get list of directories at outer_path
    dirs = [d for d in outer_path.iterdir() if d.is_dir()]

    AIS_files = []

    for dir in dirs:
        AIS_files = []
        for (dirpath, dirnames, filenames) in os.walk(outer_path / dir):
            AIS_files.extend(filenames)
            break

        for AIS_file in AIS_files:
            if ("posData" in AIS_file) or ("nearData" in AIS_file):
                continue
            day = AIS_file.split("-")[2].split(".")[0]
            if f"posData_{day}.csv" in AIS_files:
                continue

            chunks = pd.read_csv((outer_path / dir / AIS_file), chunksize=1000000,sep=',',\
                    dtype = {'mmsi': 'int32', 'lon': 'float64', 'lat': 'float64', 'sog': 'float16'}, \
                    usecols= ['mmsi','lon', 'lat', 'sog', 'date_time_utc'], \
                    parse_dates=['date_time_utc'])

            df = pd.DataFrame()
            df_chunk = pd.DataFrame()

            cnt = 0

            for chunk in chunks:
                df_chunk = some_algo(chunk)
                df = pd.concat([df, df_chunk]).reset_index(drop = True)

                cnt += 1

            df.to_csv(outer_path / dir / f"posData_{day}.csv", sep = ",")
            del df
