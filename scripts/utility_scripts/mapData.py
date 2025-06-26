import numpy as np
import datetime
import matplotlib.pyplot as plt
import pandas as pd
import scripts.utility_scripts.funcs as fnc
import gc
import time
import sys
import scripts.utility_scripts.constants as constants
from pathlib import Path



class MapData:
    def __init__(self, name = './2018-01/2018-01-01' , end = "", generate = False, max_dcpa = 1000, dcpa_hourly_batch = False):
        if not dcpa_hourly_batch:
            self.dailyBatch(name, end, generate, max_dcpa)
        else:
            self.hourlyBatch(name, end, generate, max_dcpa)

    def dailyBatch(self, name, end, generate, max_dcpa):
        self.utc = self.Utc(Path(name) / ("posData_" + end + ".csv"))
        self.name = name

        if generate:
            # print(f"Starting nearData day: {end}, month number: {num_month}/{total_months}\r")
            mm = self.utc.mmsiList

            new_nr = pd.DataFrame(index = mm, columns = mm)
            tim = time.time()
            for i, m1 in enumerate(mm):
                # print(name,"Starting with: ", i+1, "/", len(mm)+1, " time: ", round((time.time() - tim),2))
                for j, m2 in enumerate(mm):
                    if pd.isnull(new_nr.iat[i,j]):
                        if m1 != m2:
                            if i < j:
                                out = self.utc.getMinDisties(m1,m2, dis=max_dcpa)
                                new_nr.iat[i,j] = out 
                gc.collect()
                
                if np.remainder(i, 4) == 0:
                    new_nr.to_csv(Path(name) / f"nearData_{end}.csv", sep = ";")
    
    def hourlyBatch(self, name, end, generate, max_dcpa):
        save_path = Path(name) / f"hourlyNearData_{end}"
        if not save_path.exists():
            save_path.mkdir(parents=True, exist_ok=True)

        for hour in range(24):
            nearData_save_path = save_path / f"nearData_{end}_{hour}.csv"
            if nearData_save_path.exists():
                continue
            self.utc = self.Utc(Path(name) / ("posData_" + end + ".csv"), hourly_batch=True, hour=hour)
            self.name = name
            if generate:
                # print(f"Starting nearData day: {end}, month number: {num_month}/{total_months}\r")
                mm = self.utc.mmsiList

                new_nr = pd.DataFrame(index = mm, columns = mm)
                tim = time.time()
                for i, m1 in enumerate(mm):
                    # print(name,"Starting with: ", i+1, "/", len(mm)+1, " time: ", round((time.time() - tim),2))
                    for j, m2 in enumerate(mm):
                        if pd.isnull(new_nr.iat[i,j]):
                            if m1 != m2:
                                if i < j:
                                    out = self.utc.getMinDisties(m1,m2, dis=max_dcpa)
                                    new_nr.iat[i,j] = out 
                    gc.collect()
                    
                    if np.remainder(i, 4) == 0:
                        new_nr.to_csv(save_path / f"nearData_{end}_{hour}.csv", sep = ";")


    class Utc:
        def __init__(self, name, generate = False, hourly_batch = False, hour = 0):
            self.df = pd.read_csv(name, sep = ";", dtype = {'path': 'int32', \
                    'message_nr': 'int8', 'lon': 'float64', 'lat': 'float64', 'sog': 'float16', \
                    'cog': 'float16', 'true_heading': 'int16', 'nav_status': 'int8'}, \
                    parse_dates = ['date_time_utc']) 
            if hourly_batch:
                self.df = self.df[self.df['date_time_utc'].dt.hour == hour].reset_index(drop=True)

            self.mmsiList = fnc.getMmsiList(self.df)

            self.data = self.DataStore(self.df)
            self.sp_data = {}
            self.m = {}
            for m in self.df.mmsi.unique().tolist():
                self.sp_data[m] = self.Spacial_data(self.getMmsiDf(m), slack_dis = 5000)

            if generate:
                fnc.generateNearDataFile()

        def setMinMaxPos(self, mmsi, minPos, maxPos):
            self.df[self.df['mmsi'] == mmsi]['minPos'] = minPos
            self.df[self.df['mmsi'] == mmsi]['maxPos'] = maxPos

        def setDateRange(self, mmsi, date_min, date_max):
            self.df[self.df['mmsi'] == mmsi]['date_min'] = date_min
            self.df[self.df['mmsi'] == mmsi]['date_max'] = date_max

        def setMaxSpeed(self, mmsi, speed):
            self.df[self.df['mmsi'] == mmsi]['speed_max'] = speed
        
        def saveToCsv(self):
            print('Saving shipData.csv')
            self.df.to_csv(self.file, sep = ";")
    

        def setData(self, df):
            self.df = df

        def getMmsiDf(self, mmsi, slim = False):
            mmsi = np.int64(mmsi)
            if mmsi in self.m:
                return self.m[mmsi]

            self.m[mmsi] = self.df.loc[self.df.mmsi == mmsi].filter(['mmsi','lon','lat', 'date_time_utc', 'sog', 'path'], axis = 1)
            return self.m[mmsi]

        def getMmsiPairDf(self, mmsi1, mmsi2, slim = False):
            mmsi1, mmsi2 = np.int64(mmsi1), np.int64(mmsi2)
            return self.m[mmsi1].append(self.m[mmsi2]).reset_index(drop = True)


        def getMaxSpeedMmsi(self, mmsi):
            mmsi = np.int64(mmsi)
            return self.speeds[mmsi]

        def getMaxSpeedPair(self, mmsi1, mmsi2):
            return self.speeds[mmsi1] + self.speeds[mmsi2] 

        def getMmsiList(self):
            return self.mmsiList

        def getDfsiesInSpace(self, m1, m2):
            ret_dfs = []
            path_list = self.m[m1].path.unique().tolist()
            for p in path_list:
                if len(path_list) > 1:
                    df = self.m[m1][self.m[m1]['path'] == p].reset_index(drop = True)
                else:
                    df = self.m[m1]
                space = self.sp_data[m2]
                df_inside = df.loc[df.apply(lambda x: space.inSpacialData(x['lon'], x['lat'], x['date_time_utc']), axis = 1)]
                index_list = df_inside.index.to_list()
                if len(index_list) <= 1:
                    continue 

                while len(index_list) > 2:
                    if index_list[1] - index_list[0] > 10:
                        del index_list[0]
                        continue
                    if index_list[-1] - index_list[-2] > 10:
                        del index_list[-1]
                        continue
                    break

                index = 1
                del_indexes = []
                while index < (len(index_list)-1):
                    if index_list[index] - index_list[index - 1] <= 10 and index_list[index+1] - index_list[index] <= 10:
                        del_indexes.append(index)

                    if index_list[index] - index_list[index - 1] > 10 and index_list[index+1] - index_list[index] > 10:
                        del_indexes.append(index)
                    index += 1

                for i in reversed(del_indexes):
                    del index_list[i]

                i = 0
                while i + 1 < len(index_list):
                    if index_list[i] != 0:
                        index_list[i] -= 0
                    index_list[i+1] += 1
                    i += 2

                if np.remainder(len(index_list),2) == 1:
                    print("ODD INDEX NUMBERS")
                    #print(df_inside.index.to_list())
                    #print(index_list)
                    #print(del_indexes)

                i = 0
                while i + 1 < (len(index_list)):
                    ret_dfs.append(df.loc[index_list[i]:index_list[i+1]].reset_index(drop = True)) # OLD used iloc. Gave empty output

                    i += 2
            return ret_dfs 

        def getSharedSpacialDataDfs(self, m1, m2, dis = 5000):
            if len(self.m[m1]) <= 1 or len(self.m[m2]) <= 1:
                return []
            list_m1 = self.getDfsiesInSpace(m1, m2)
            list_m2 = self.getDfsiesInSpace(m2, m1)

            if len(list_m1) == 0 or len(list_m2) == 0:
                return []


            ret_list = []
            list_m1 = [df for df in list_m1 if len(df) > 1]
            list_m2 = [df for df in list_m2 if len(df) > 1]

            for i, df_m1 in enumerate(list_m1):
                if len(df_m1) <= 1: # dårlig løsning
                    continue
                for df_m2 in list_m2:
                    if len(df_m2) <= 1: # dårlig løsning
                        continue
                    dfPair = pd.concat([df_m1, df_m2], ignore_index=True)
                    # dfPair = df_m1.append(df_m2).reset_index(drop = True)
                    #print(dfPair)
                    date_min, date_max = fnc.getDateRange(dfPair, m1, m2)
                    dfPair = fnc.getTimeDf(dfPair,date_min,date_max)
                    if not dfPair.empty:
                        ret_list.append(dfPair)
                # print("Finished with: ", i+1, "/", len(list_m1))
            del list_m1, list_m2
            return ret_list

        def getMinDisties(self, m1, m2, res_sec = 5*60, dis = 1000, res_meter = 1000): # TODO MAX DCPA?

            if self.m[m1].iat[0, 3] > self.m[m2].iat[-1, 3] or self.m[m1].iat[-1, 3] < self.m[m2].iat[0, 3]:
                return [[-1, '--', None]]

            df_list = self.getSharedSpacialDataDfs(m1, m2, dis = dis)

            return_list = []
            points = 0

            for df in df_list:
                if len(df.mmsi.unique().tolist()) < 2:
                    continue
                vel_max = fnc.knots_to_mps(2*df.sog.max())
                vel_max = vel_max if vel_max > 0 else 0.001
                date_min, date_max = fnc.getDateRange(df, m1, m2)
                data_start = date_min
                dis_start = fnc.getDisMmsiMeter(df, m1, m2, date_min)
                dis_stop = fnc.getDisMmsiMeter(df, m1, m2, date_max)
                dis_return = dis
                while (date_min < date_max):
                    points += 1
                    res_seconds = int(np.maximum(res_sec, int((date_max - date_min).total_seconds()/10)))
                    dis_max = np.maximum(dis_start, dis_stop)
                    dis_min = np.min([dis_start, dis_stop, dis])
                    diff_start_stop = np.maximum(dis_max - dis_min, res_meter)
                    tim = int(np.round(diff_start_stop / vel_max,0))

                    if dis_start > dis_stop:
                        date_min = date_min + datetime.timedelta(0, tim if tim > res_seconds else res_seconds)
                        if date_min >= date_max:
                            dis_return = dis_stop
                            date_return = date_max

                            break
                        dis_start = fnc.getDisMmsiMeter(df, m1, m2, date_min)
                    else:
                        date_max = date_max - datetime.timedelta(0, tim if tim > res_seconds else res_seconds)
                        if date_max <= date_min:
                            dis_return = dis_start
                            date_return = date_min

                            break
                        dis_stop = fnc.getDisMmsiMeter(df, m1, m2, date_max)

                if dis_return < dis:
                    return_list.append([dis_return, '--', date_return])
                del df
            if len(return_list) != 0:
                return return_list
            return [[-1, '--', None]]

        def plotBoatz(self, df, highlight = [0]):
            mm = fnc.getMmsiList(df)
            print(df)
            for m in mm:
                df_tmp = fnc.getMmsiDf(df, m)
                lat = df_tmp.lat.tolist()
                lon = df_tmp.lon.tolist()
                plt.plot(lon[0], lat[0], 'o',label = 'First point: ' + str(m))
                if fnc.getDisToMeter(lon[0], lat[0], lon[(len(lon)-1)//2], lat[(len(lat)-1)//2]) < 100:
                    plt.plot(lon, lat, '*', label=m)
                else:
                    if m in highlight:
                        plt.plot(lon, lat, linewidth=4, label=m)
                    else: 
                        plt.plot(lon, lat, label=m)
            plt.show()

        class DataStore:
            def __init__(self, df):
                self.minPos = {}
                self.maxPos = {}
                self.maxSpeed = {}

                mm = fnc.getMmsiList(df)
                for m in mm:
                    self.minPos[m], self.maxPos[m] = fnc.getMinMaxPos(fnc.getMmsiDf(df, m))
                    self.maxSpeed[m] = fnc.knots_to_mps(df.sog.max())
            
            def getSharedArea(self, m1, m2):
                try:
                    return np.maximum(self.minPos[m1], self.minPos[m2]), np.minimum(self.maxPos[m1], self.maxPos[m2])
                except:
                    return ([0,0],[0,0])

        class Spacial_data:
            def __init__(self, df, slack_dis):
                self.chunks = []
                if 'path' not in df.columns.to_list():
                    df['path'] = 1
                for p in df.path.unique().tolist():
                    df_p = df[df['path'] == p].reset_index(drop = True)
                    df_length = len(df_p)
                    
                    pieces = [1000, 500, 200, 100, 50,35, 25, 20, 15, 10, 5, 2, 1]
                    piece_size = df_length
                    for p in pieces:
                        piece_size = df_length // p
                        if piece_size > 20:
                            break
                    index = 0

                    while index < df_length:
                        df_piece = df_p.iloc[index:index+piece_size+2]
                        chunk = self.special_chunk(df_piece['lon'].min(), df_piece['lon'].max(), 
                                              df_piece['lat'].min(), df_piece['lat'].max(),
                                              df_piece.iat[0,3], df_piece.iat[-1,3])
                        chunk.addSlack(slack_dis)
                        self.chunks.append(chunk)
                        del df_piece, chunk
                        
                        index += piece_size

            def inSpacialData(self, lon, lat, date):
                start, stop = 0, len(self.chunks)-1

                if date < self.chunks[start].minDate:
                    return False
                if date > self.chunks[stop].maxDate:
                    return False

                while True:
                    mid = (stop + start) // 2
                    #self.chunks[mid].printChunk()
                    direction = self.chunks[mid].inChunkDate(date)
                    if direction == -1:
                        if mid >= stop:
                            return self.chunks[mid].inChunk(lon, lat, date)
                        stop = mid 
                        continue
                    if direction == 1:
                        start = mid if mid > start else start + 1
                        continue
                    return self.chunks[mid].inChunk(lon, lat, date)
                


            class special_chunk:
                def __init__(self, minLon, maxLon, minLat, maxLat, minDate, maxDate):
                    for cor in constants.DOCKS:
                        if (fnc.getDisToMeter(minLon, minLat, cor[1], cor[0]) <= 1000) and \
                                (fnc.getDisToMeter(maxLon, maxLat, cor[1], cor[0]) <= 1000):
                            minLon, minLat, maxLon, maxLat = 0, 0, 0, 0

                    self.minLon = minLon    
                    self.maxLon = maxLon
                    self.minLat = minLat
                    self.maxLat = maxLat
                    self.minDate = minDate
                    self.maxDate = maxDate

                def addSlack(self, slack_dis):
                    if self.minLon == 0:
                        return
                    R = 6362132
                    self.minLon -= (slack_dis / R) * (180 / np.pi) / np.cos(self.minLat * np.pi/180)
                    self.minLat -= (slack_dis / R) * (180 / np.pi)
                    self.maxLon += (slack_dis / R) * (180 / np.pi) / np.cos(self.maxLat * np.pi/180)
                    self.maxLat += (slack_dis / R) * (180 / np.pi)

                def inChunkDate(self, date):
                    if self.minDate > date:
                        return -1
                    if self.maxDate < date:
                        return 1
                    return 0


                def inChunk(self,lon,lat, date):
                    if self.minLon > lon or lon > self.maxLon:
                        return False
                    if self.minLat > lat or lat > self.maxLat:
                        return False
                    if self.minDate > date or date > self.maxDate:
                        return False
                    return True

                def printChunk(self):
                    print(self.minLon, self.maxLon, self.minLat, self.maxLat, self.minDate, self.maxDate)


    class NearData:
        def __init__(self, name):
            nr = pd.read_csv(name, sep = ";")

            nr.drop(nr.columns[nr.columns.str.contains('unnamed',case = False)],axis = 1, inplace = True)
            all_col = nr.columns.to_list()
            mm = all_col
            self.dic = {}

            for i,m1 in enumerate(mm):
                dis = []
                for m2 in all_col:
                    if not(isinstance(nr[m2][i], float)):
                        tup = (tuple(nr[m2][i][1:-1].split(', ')))
                        if tup[0] != '-1':
                            if m1 not in self.dic:
                                self.dic[m1] = []
                            dis = float(tup[0])
                            date = datetime.datetime.strptime(tup[1][11:-2], "%Y-%m-%d %H:%M:%S")
                            self.dic[m1].append(self.DataPair(dis, date, m2))

            for m1 in self.dic:
                for p1 in self.dic[m1]:
                    rem = False
                    for p2 in self.dic[m1]:
                        if p1 != p2:
                            hourDiff = np.abs((p1.gdate() - p2.gdate()).total_seconds()*0.000277777778)
                            if hourDiff < 0.5:
                                self.dic[m1].pop(self.dic[m1].index(p2))
                                rem = True
                    if rem:
                        self.dic[m1].pop(self.dic[m1].index(p1))

        def printDir(self):
            for m1 in self.dic:
                print()
                print("DATA for mmsi: %s:" % (m1))
                for i, p1 in enumerate(self.dic[m1]):
                    p1.printAll()

        class DataPair:
            def __init__(self, dis, date, mmsi):
                self.dis = dis
                self.date = date
                self.mmsi = mmsi

            def gdate(self):
                return self.date

            def printD(self):
                print(self.date)

            def printAll(self):
                print("MMSI: %s - %s, dis: %s" % (self.mmsi,self.date, self.dis))

if __name__ == '__main__':
    mp = MapData(generate = True) 
