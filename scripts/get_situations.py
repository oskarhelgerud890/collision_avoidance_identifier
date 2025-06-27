import datetime
import ast
import string
import random
import os
from ast import literal_eval
import json
import pandas as pd
import numpy as np
import scripts.utility_scripts.funcs as fnc
import time
import gc
import psutil
import sys

from glob import glob
import multiprocessing as mp

import random

from pathlib import Path

multi = False # Set to True for multiprocessing, False for single processing. Often slower, but more memory efficient

def lookForEncByNearTime(df, mmsi1, mmsi2, dis_range, date_nearest, res_sec=5*60):

    date_min, date_max = fnc.getDateRange(df, mmsi1, mmsi2)
    if isinstance(date_nearest, datetime.datetime):
        None
    elif isinstance(date_nearest, str):
        tim = datetime.datetime.strptime(date_nearest, '%H:%M:%S').time()
        if date_min.date() != date_max.date():
            print("ERROR date in getNumbericalData unclear")
        else:
            date_nearest = date_min
            date_nearest = date_nearest.replace(hour = tim.hour, minute = tim.minute, second = tim.second)

    dis_start = dis_range
    dis_end = dis_range
    date_start = date_nearest
    date_end = date_nearest
    date_min, date_max = fnc.getDateRange(df, mmsi1, mmsi2)
    vel_max = df.sog.max()  # relative max speed
    vel_max = np.maximum(vel_max, 1)
    while(date_end <= date_max and dis_end <= dis_range):
        tim = (dis_range - dis_end) // vel_max
        date_end = date_end + datetime.timedelta(0, tim if tim > res_sec else res_sec)
        if date_end > date_max:
            break
        dis_end = fnc.getDisMmsiMeter(df, mmsi1, mmsi2, date_end)

    while(date_start >= date_min and dis_start <= dis_range):
        tim = (dis_range - dis_start) // vel_max
        date_start = date_start - datetime.timedelta(0, tim if tim > res_sec else res_sec)
        if date_end > date_max:
            break
        dis_start = fnc.getDisMmsiMeter(df, mmsi1, mmsi2, date_start)
    return [df.lon.min(), df.lat.min()], [df.lon.max(), df.lat.max()], date_start, date_end


class NearData:
    def __init__(self, folder_name, near_name):
        self.nr = pd.read_csv(near_name, delimiter=';', low_memory = False)
        self.nr.drop(self.nr.columns[self.nr.columns.str.contains('unnamed',case = False)],axis = 1, inplace = True)
        self.all_col = self.nr.columns.to_list()
        self.all_col.reverse()
        self.folder_name = folder_name
        self.encs = pd.DataFrame(columns =['date_start', 'date_stop', 'number_of_boats', 'core_area', 'outer_area'])

        if not os.path.exists(folder_name):
            os.makedirs(folder_name)

        mm = self.all_col
        self.dic = {}
        for i, m1 in enumerate(mm):
            dis = []
            for m2 in self.all_col:
                if not(isinstance(self.nr[m2][i], float)):
                    string = self.nr[m2][i]
                    string = string.replace("[-1, '--', None]", "")
                    string = string.replace("Timestamp(", "")
                    string = string.replace(")", "")

                    arr = literal_eval(string)

                    if len(arr) == 0:
                        continue
                    for a in arr:
                        if m1 not in self.dic:
                            self.dic[m1] = []
                        dis = a[0]
                        typ = a[1]
                        date = datetime.datetime.strptime(a[2], "%Y-%m-%d %H:%M:%S")

                        fileName = './encs/' + str(m1) + '_' + str(m2) + '_' + date.strftime("%m-%d-%Y, %H-%M-%S") + '.csv'
                        if os.path.exists(fileName):
                            continue
                        self.dic[m1].append(self.DataPair(dis, typ, date, m2))

    def setDf(self, df):
        self.df = df
        self.minDate = self.df.date_time_utc.min() + datetime.timedelta(0, 60*60)
        self.maxDate = self.df.date_time_utc.max() - datetime.timedelta(0, 60*60)

    def lookForEncByNearTime(self, mmsi1, mmsi2, dis_range, date_nearest, res_sec=5*60):
        mmsi1, mmsi2 = np.int64(mmsi1), np.int64(mmsi2)
        df = self.df[(self.df['mmsi'] == mmsi1) | (self.df['mmsi'] == mmsi2)].reset_index(drop = True)

        date_min, date_max = fnc.getDateRange(df, mmsi1, mmsi2)

        if isinstance(date_nearest, datetime.datetime):
            None
        elif isinstance(date_nearest, str):
            tim = datetime.datetime.strptime(date_nearest, '%H:%M:%S').time()
            if date_min.date() != date_max.date():
                print("ERROR date in getNumbericalData unclear")
            else:
                date_nearest = date_min
                date_nearest = date_nearest.replace(hour = tim.hour, minute = tim.minute, second = tim.second)

        dis_start = dis_range
        dis_end = dis_range
        date_start = date_nearest
        date_end = date_nearest

        vel_max = df.sog.max()  # relative max speed
        vel_max = np.maximum(vel_max, 0.001)

        while(date_end <= date_max and dis_end <= dis_range):
            tim = (dis_range - dis_end) // vel_max
            date_end = date_end + datetime.timedelta(0, tim if tim > res_sec else res_sec)
            if date_end > date_max:
                break
            dis_end = fnc.getDisMmsiMeter(df, mmsi1, mmsi2, date_end)

        while(date_start >= date_min and dis_start <= dis_range):
            tim = (dis_range - dis_start) // vel_max
            date_start = date_start - datetime.timedelta(0, tim if tim > res_sec else res_sec)
            if date_end > date_max:
                break
            dis_start = fnc.getDisMmsiMeter(df, mmsi1, mmsi2, date_start)

        df = df[df['date_time_utc'].apply(lambda d: d >= date_start and d <= date_end)]

        return [df.lon.min(), df.lat.min()], [df.lon.max(), df.lat.max()], date_start, date_end


    def getEncs(self, name):
        for m in self.all_col:
            if m not in self.dic:
                continue
            for data in self.dic[m]:
                if len(data.mmsi) == 0:
                    continue
                if self.minDate > data.date or self.maxDate < data.date:
                    self.dic[m].remove(data)
                    continue

                try:
                    specs = self.lookForEncByNearTime(m, data.mmsi, 5000, data.date)
                    core_area = [specs[0].copy(), specs[1].copy()]
                    outer_area = [specs[0].copy(), specs[1].copy()]
                    outer_area = fnc.increaseLonLatArea(outer_area, 10000)
                except:
                    continue

                if (specs[3] - specs[2]).total_seconds() > 60*60:
                    self.dic[m].remove(data)
                    continue
                start_date = specs[2] - datetime.timedelta(minutes = 5)
                stop_date = specs[3] + datetime.timedelta(minutes = 5)
                if fnc.getDisToMeter(specs[0][0],specs[0][1],specs[1][0],specs[1][1]) < 1000:
                    self.dic[m].remove(data)
                    continue
                df = self.df[(self.df['lon'] >= outer_area[0][0]) & (self.df['lat'] >= outer_area[0][1]) & \
                        (self.df['lon'] <= outer_area[1][0]) & (self.df['lat'] <= outer_area[1][1]) & \
                        (self.df['date_time_utc'] >= start_date) & (self.df['date_time_utc'] <= stop_date)]
                if len(df) == 0:
                    continue

                self.saveEnc(df, start_date, stop_date, core_area, outer_area)
                self.dic[m].remove(data)

                del df

    def saveEnc(self, df, date_start, date_stop, core_area, outer_area):
        fileName = str(self.folder_name) + "/Case - " + date_start.strftime("%m-%d-%Y, %H-%M-%S") \
                + ' - ' + ''.join(random.choices(string.ascii_uppercase + string.digits, k=5))

        # if corea_area in some outer_area and date_start date_stop in date_start date_stop return
        date_start_check = date_start
        date_stop_check = date_stop

        outer_area_saved = np.array(self.encs.outer_area.to_list())

        if np.shape(outer_area_saved) == (2,2):
            outer_area_saved = outer_area_saved.reshape(1,2,2)

        if len(outer_area_saved) > 1: 
            try:
                if np.any(\
                    np.array([t<= date_start_check for t in self.encs.date_start.to_list()]) \
                    & np.array([t<= date_stop_check for t in self.encs.date_stop.to_list()]) \
                    & np.array(outer_area_saved[:,0,0] <= core_area[0][0]) \
                    & np.array(outer_area_saved[:,0,1] <= core_area[0][1]) \
                    & np.array(outer_area_saved[:,1,0] >= core_area[1][0]) \
                    & np.array(outer_area_saved[:,1,1] >= core_area[1][1])):
                        # if not multi: print("Redundant enc")
                        return
            except Exception as ex:
                print(self.encs)
                print(core_area)
                print(outer_area_saved)
                if not multi: input(ex)

        number_of_boats = len(df.mmsi.unique().tolist())
        data_array = [date_start, date_stop, number_of_boats, core_area, outer_area]
        columns_array = columns = ['date_start', 'date_stop', 'number_of_boats', 'core_area', 'outer_area']

        df_info = pd.DataFrame([data_array], columns = columns_array) 

        df.to_csv(str(fileName + '.csv'), sep = ';', index = False)
        df_info.to_csv(str(fileName + '_info' + '.csv'), sep = ';', index = False)
        self.encs = pd.concat([self.encs, df_info], ignore_index= True).reset_index(drop = True)


    class DataPair:
        def __init__(self, dis, typ, date, mmsi):
            self.dis = dis
            self.date = date
            self.typ = typ
            self.mmsi = mmsi

        def gdate(self):
            return self.date



def processTimespan(folder, AIS_name, near_name):
    nr = NearData(folder, near_name)
    try:
        df = pd.read_csv(AIS_name, sep = ';', dtype = {'source': 'category', \
                'lon': 'float64', 'lat': 'float64', 'sog': 'float16', \
                'cog': 'float16'}, \
                parse_dates = ['date_time_utc']) 
    except (ValueError, TypeError) as e:
        date = Path(AIS_name).stem
        print(f'Error reading AIS data at date: {date}, skipping. Check for missing or malformed data.')
        return

    nr.setDf(df)
    del df
    nr.getEncs("")

    del nr
    gc.collect()

def daily_case_generator(directories, filename, grandparent_folder, data_parent):
    for dir in directories:
        encounter_month_path = grandparent_folder / "Data" / "Processing_files" / "Encounters" / filename / dir.name
        if (encounter_month_path.exists() and any(encounter_month_path.iterdir())):
            print(f'Encounters already found for {filename} in {dir.name}. Skipping.')
            continue

        proc = []
        all_files = [y for x in os.walk(dir) for y in glob(os.path.join(x[0], '*.csv'))]
        AIS_files = [x for x in all_files if not ('near' in x) and not ('pos' in x)]

        for AIS_file in AIS_files:
            date = Path(AIS_file).stem
            end = (Path(AIS_file).stem).split("-")[-1]
            near_file = str(data_parent / dir / f'nearData_{end}.csv')

            folder = dir.stem
            encounter_folder = grandparent_folder / "Data" / "Processing_files" / "Encounters" / filename / folder / date

            if multi:
                while psutil.virtual_memory().percent > 80 or psutil.cpu_percent() > 60:
                    time.sleep(60)

                p = mp.Process(target = processTimespan, args = (encounter_folder, AIS_file, near_file, ))
                proc.append(p)
                p.start()

                sys.stdout.flush()
                sys.stdout.write("###Children working %s        \r \r" % (len(proc)) )

                if len(proc) < 10:
                    time.sleep(1) # to let processes catch up and get accurate reading of usage

                while psutil.virtual_memory().percent > 80 or psutil.cpu_percent() > 80 or len(proc) > 5:
                    for ps in proc:
                        ps.join(timeout = 0)
                        if not ps.is_alive():
                            proc.remove(ps)
                    time.sleep(0.5)
            else:
                processTimespan(encounter_folder, AIS_file, near_file)

def hourly_case_generator(directories, filename, grandparent_folder, data_parent):
    for dir in directories:
        encounter_month_path = grandparent_folder / "Data" / "Processing_files" / "Encounters" / filename / dir.name
        if (encounter_month_path.exists() and any(encounter_month_path.iterdir())):
            print(f'Encounters already found for {filename} in {dir.name}. Skipping.')
            continue

        proc = []
        all_files = [y for x in os.walk(dir) for y in glob(os.path.join(x[0], '*.csv'))]
        AIS_files = [x for x in all_files if not ('near' in x) and not ('pos' in x)]

        total_files = len(AIS_files) * 24  # Assuming 24 hours for each AIS file
        file_nr = 0

        for AIS_file in AIS_files:
            date = Path(AIS_file).stem
            end = (Path(AIS_file).stem).split("-")[-1]
            for hour in range(24):  
                near_file = str(data_parent / dir / f'hourlyNearData_{end}' / f'nearData_{end}_{hour}.csv')
                file_nr += 1
                if not os.path.exists(near_file):
                    continue

                folder = dir.stem
                encounter_folder = grandparent_folder / "Data" / "Processing_files" / "Encounters" / filename / folder / date

                if multi:
                    while psutil.virtual_memory().percent > 80 or psutil.cpu_percent() > 60:
                        time.sleep(60)

                    p = mp.Process(target = processTimespan, args = (encounter_folder, AIS_file, near_file))
                    proc.append(p)
                    p.start()


                    sys.stdout.flush()
                    sys.stdout.write(
                         "Get situation working file %s/%s - children working %s        \r" % (file_nr, total_files, len(proc)))

                    if len(proc) < 10:
                        time.sleep(1) # to let processes catch up and get accurate reading of usage

                    while psutil.virtual_memory().percent > 80 or psutil.cpu_percent() > 80 or len(proc) > 5:
                        for ps in proc:
                            ps.join(timeout = 0)
                            if not ps.is_alive():
                                proc.remove(ps)
                        time.sleep(0.5)
                else:
                    sys.stdout.flush()
                    sys.stdout.write(
                         "Get Situations - working file %s/%s\r" % (file_nr, total_files))
                    processTimespan(encounter_folder, AIS_file, near_file)

def main(filename, specific_month, hourly_batch = False):
    script_path = Path(__file__).resolve()
    grandparent_folder = (script_path.parent).parent

    data_parent = grandparent_folder / "Data" / "Processing_files" / "AIS_data_docked_vessels_removed" / filename

    directories = [d for d in data_parent.iterdir() if d.is_dir()]

    if specific_month != None:
        directories = [d for d in directories if d.name == specific_month]

    if hourly_batch:
        hourly_case_generator(directories, filename, grandparent_folder, data_parent)
    else:
        daily_case_generator(directories, filename, grandparent_folder, data_parent)
