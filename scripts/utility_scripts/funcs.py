import numpy as np
import datetime
import matplotlib.pyplot as plt
import matplotlib.collections as mcoll
import matplotlib.path as mpath
import pandas as pd
from functools import wraps
from time import time
from math import radians, cos, sin, asin, sqrt, pi

def timing(f):
    """This is just a wrap for tesing and improving the speed of different functions"""
    @wraps(f)
    def wrap(*args, **kw):
        if True: # Set to True to disable
            result = f(*args, **kw)
            return result
        ts = time()
        result = f(*args, **kw)
        te = time() - ts
        if te > 0.000001:
            print('Time: %2.20f sec, func:%r' % \
              (te, f.__name__))
        return result
    return wrap

def mem_usage(df):
    """Print memory usage of DataFrame"""
    if isinstance(df.pd.DataFrame):
        usage_b = df.memory_usage(deep=True).sum()
    else: # we assume if not a df it's a series
        usage_b = df.memory_usage(deep=True)
    usage_mb = usage_b / 1024 ** 2 # convert bytes to megabytes
    return "{:03.2f} MB".format(usage_mb)

def dataType(df):
    """Print datatypes of DataFrame"""
    dtypes = df.dtypes
    dtypes_col = dtypes.index
    dtypes_type = [i.name for i in dtypes.values]
    column_types = dict(zip(dtypes_col, dtypes_type))
    return column_types

def getArea(df):
    """Get area a DataFrame span"""
    return ([df.lon.min(), df.lat.min()], [df.lon.max(), df.lat.max()])

def areaDiagMeter(df):
    """Get the diagonal distance a DataFrame span"""
    area = getArea(df)
    return getDisToMeter(area[0][0], area[0][1], area[1][0], area[1][1])


def increaseLonLatArea(area, dis):
    """Increase a Lon-Lat area by a distance in meter"""
    R = 6362132
    area[0][0] -= (dis / R) * (180 / np.pi) / np.cos(area[0][1] * np.pi/180)
    area[0][1] -= (dis / R) * (180 / np.pi)
    area[1][0] += (dis / R) * (180 / np.pi) / np.cos(area[1][1] * np.pi/180)
    area[1][1] += (dis / R) * (180 / np.pi)
    return area

def getCommonArea(df, m1, m2, dis):
    """Get shared Lon-Lat area of two mmsi' in a DataFrame and add some distance"""
    area_m1 = getArea(getMmsiDf(df, m1))
    area_m2 = getArea(getMmsiDf(df, m2))

    area = ([np.maximum(area_m1[0][0],  area_m2[0][0]),np.maximum(area_m1[0][1],  area_m2[0][1])],
        [np.minimum(area_m1[1][0],  area_m2[1][0]),np.minimum(area_m1[1][1],  area_m2[1][1])])

    R = 6362132
    area[0][0] -= (dis / R) * (180 / np.pi) / np.cos(area[0][1] * np.pi/180)
    area[0][1] -= (dis / R) * (180 / np.pi)
    area[1][0] += (dis / R) * (180 / np.pi) / np.cos(area[1][1] * np.pi/180)
    area[1][1] += (dis / R) * (180 / np.pi)
    return area

def getSharedSpacialDataDfs(df_m1, df_m2, m1,m2, spacial_data_m1, spacial_data_m2, dis = 5000):
    """Get a list of DataFrames inside its pairwise spacial_data"""
    if len(df_m1) == 0 or len(df_m2) == 0:
        return [df]

    list_m1 = getDfsiesInSpace(df_m1, spacial_data_m2)
    list_m2 = getDfsiesInSpace(df_m2, spacial_data_m1)

    if len(list_m1) == 0 or len(list_m2) == 0:
        return [pd.DataFrame(columns = df_m1.columns)]

    ret_list = []

    for df_m1 in list_m1:
        for df_m2 in list_m2:

            # dfPair = df_m1.append(df_m2).reset_index(drop = True) # OLD
            dfPair = pd.concat([df_m1, df_m2]).reset_index(drop = True)
            date_min, date_max = getDateRange(dfPair, m1, m2)
            dfPair = getTimeDf(dfPair,date_min,date_max)
            if len(dfPair) != 0:
                ret_list.append(dfPair)
    del list_m1, list_m2
    return ret_list

def getSharedAreaDfs(df, m1,m2,dis = 5000, prevCount = 0):
    """Get shared Lon-Lat area"""
    if len(df) == 0:
        return [df]

    df_m1 = getMmsiDf(df, m1)
    area_m1 = getArea(df_m1)
    df_m2 = getMmsiDf(df, m2)
    area_m2 = getArea(df_m2)

    area = ([np.maximum(area_m1[0][0],  area_m2[0][0]),np.maximum(area_m1[0][1],  area_m2[0][1])],
        [np.minimum(area_m1[1][0],  area_m2[1][0]),np.minimum(area_m1[1][1],  area_m2[1][1])])

    R = 6362132

    area[0][0] -= (dis / R) * (180 / np.pi) / np.cos(area[0][1] * np.pi/180) 
    area[0][1] -= (dis / R) * (180 / np.pi) 
    area[1][0] += (dis / R) * (180 / np.pi) / np.cos(area[1][1] * np.pi/180) 
    area[1][1] += (dis / R) * (180 / np.pi) 

    list_m1 = []
    for p in df_m1.path.unique().tolist():
        list_m += getDfsiesInArea(df_m1[df_m1['path'] == p], area)
    list_m2 = []
    for p in df_m1.path.unique().tolist():
        list_m += getDfsiesInArea(df_m2[df_m2['path'] == p], area)

    del df_m1,df_m2

    if len(list_m1) == 0 or len(list_m2) == 0:
        return [pd.DataFrame(columns = df.columns)]

    ret_list = []

    for df_m1 in list_m1:
        for df_m2 in list_m2:

            # dfPair = df_m1.append(df_m2).reset_index(drop = True) # OLD
            dfPair = pd.concat([df_m1, df_m2]).reset_index(drop = True)
            dfPair = getSharedAreaDf(dfPair, m1, m2, dis = dis)
            if len(dfPair) != 0:
                ret_list.append(dfPair)
    del list_m1, list_m2
    return ret_list

@timing
def getSharedAreaDf(df, m1, m2, dis = 5000):

    if len(df.mmsi.unique().tolist()) < 2:
        return pd.DataFrame(columns = df.columns)

    org_len = len(df)

    try:
        date_min, date_max = getDateRange(df, m1, m2)
    except:
        print(df.mmsi.unique().tolist())
        input("Error press to continue")
    df = getTimeDf(df, date_min, date_max)

    if len(df) == 0:
        return df 

    df_m1 = getMmsiDf(df, m1)
    area_m1 = getArea(df_m1)
    df_m2 = getMmsiDf(df, m2)
    area_m2 = getArea(df_m2)

    area = ([np.maximum(area_m1[0][0],  area_m2[0][0]),np.maximum(area_m1[0][1],  area_m2[0][1])],
        [np.minimum(area_m1[1][0],  area_m2[1][0]),np.minimum(area_m1[1][1],  area_m2[1][1])])

    R = 6362132
    area[0][0] -= (dis / R) * (180 / np.pi) / np.cos(area[0][1] * np.pi/180)
    area[0][1] -= (dis / R) * (180 / np.pi)
    area[1][0] += (dis / R) * (180 / np.pi) / np.cos(area[1][1] * np.pi/180)
    area[1][1] += (dis / R) * (180 / np.pi)

    df_m1 = getDfInArea(df_m1, area)
    df_m2 = getDfInArea(df_m2, area)

    if len(df_m1) == 0 or len(df_m2) == 0:
        return pd.DataFrame(columns = df.columns)

    # df = df_m1.append(df_m2).reset_index(drop = True) # OLD
    df = pd.concat([df_m1, df_m2]).reset_index(drop = True)
    
    date_min, date_max = getDateRange(df, m1, m2)
    df = getTimeDf(df, date_min, date_max)

    del df_m1, df_m2, area_m1, area_m2, area

    if (org_len - len(df)) < 1:
        return df
    return getSharedAreaDf(df, m1, m2, dis = dis)

def getAng(a1, a2):
    """Absolute degree angle between two degrees"""
    return int(180 - abs(abs(a1 - a2) - 180))

#def disMoved(df):
#   try:
#       return getDisToMeter(df.iat[0,1], df.iat[0,2], df.iat[-1,1], df.iat[-1,2])
#   except:
#       print(df)
#       print(df.iat[0,1], df.iat[0,2])
#       input("S")
#       return 0

def getMinMaxPos(df):
    """Get area of all data inside a DataFrame"""
    minLon = df.lon.min()
    minLat = df.lat.min()
    maxLon = df.lon.max()
    maxLat = df.lat.max()

    return [minLon, minLat], [maxLon, maxLat]


def getDfsiesInSpace(df, space):
    """Gets a list of DataFrame pieces inside a spacial_data"""
    df_inside = df.loc[df.apply(lambda x: space.inSpacialData(x['lon'], x['lat'], x['date_time_utc']), axis = 1)]

    index_list = df_inside.index.to_list()

    if len(index_list) <= 1:
        return pd.DataFrame(columns = df.columns)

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

        if index_list[index] - index_list[index - 1] >= 10 and index_list[index+1] - index_list[index] >= 10:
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
        print(df_inside.index.to_list())
        print(index_list)

    ret_dfs = []

    i = 0
    while i + 1 < (len(index_list)):
        ret_dfs.append(df.iloc[index_list[i]:index_list[i+1]].reset_index(drop = True))
        i += 2

    del df_inside

    return ret_dfs 

def getDfsiesInArea(df, area):
    """Not in use"""
    df_inside = df.loc[(df['lon'] >= area[0][0]) & (df['lat'] >= area[0][1])
                 & (area[1][0] >= df['lon']) & (area[1][1] >= df['lat'])]

    index_list = df_inside.index.to_list()

    if len(index_list) <= 1:
        return pd.DataFrame(columns = df.columns)

    index = 1
    del_indexes = []
    while index < (len(index_list)-1):
        if index_list[index] - index_list[index - 1] <= 10 and index_list[index+1] - index_list[index] <= 10:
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

    ret_dfs = []

    i = 0
    while i + 1 < (len(index_list)):
        ret_dfs.append(df.iloc[index_list[i]:index_list[i+1]].reset_index(drop = True))
        i += 2

    del df_inside

    return ret_dfs 

@timing
def getDfInArea(df, area):
    df_inside = df[(df['lon'] >= area[0][0]) & (df['lat'] >= area[0][1])
                 & (area[1][0] >= df['lon']) & (area[1][1] >= df['lat'])]

    index_list = df_inside.index.to_list()
    if len(index_list) == 0:
        return pd.DataFrame(columns = df.columns)
    if index_list[0] != 0:
        index_list[0] -= 1
    ret_df = df.iloc[index_list[0]:index_list[-1]+1].reset_index(drop = True)

    del df_inside

    return ret_df

@timing
def getTimeDf(df, start, end):
    """Cuts a DataFrame with a start and stop date, 
    it will interpolate coordinates and speeds so that the DataFrame start 
    and stop with the start and stop date as long as there are data to interpolate between"""

    if isinstance(start, str):
        tim_start = datetime.datetime.strptime(start, '%H:%M:%S').time()
        date = df.at[0, 'date_time_utc']
        start_date = date
        start_date = start_date.replace(hour = tim_start.hour, minute = tim_start.minute, second = tim_start.second)
    else:
        start_date = start

    if isinstance(end, str):
        tim_end = datetime.datetime.strptime(end, '%H:%M:%S').time()
        date = df.at[0, 'date_time_utc']
        end_date = date
        end_date = end_date.replace(hour = tim_end.hour, minute = tim_end.minute, second = tim_end.second)
    else:
        end_date = end

    mmsi_list = df.mmsi.drop_duplicates().to_list() 
    return_df = pd.DataFrame(columns = df.columns)
    for mm in mmsi_list:
        mmsi_df = df.loc[df.mmsi == mm].reset_index(drop=True)
        date_min, date_max = mmsi_df.at[0,'date_time_utc'], mmsi_df['date_time_utc'].iloc[-1]
        if date_max < start_date or date_min > end_date:
            continue
        if (date_min < start_date):
            mmsi_df = addDataToDf(mmsi_df, start_date) 
        if (date_max > end_date):
            mmsi_df = addDataToDf(mmsi_df, end_date) 
        # return_df = return_df.append(mmsi_df, ignore_index = True) # OLD
        if(len(return_df) == 0):
            return_df = mmsi_df
        else:
            return_df = pd.concat([return_df, mmsi_df], ignore_index=True)
        del mmsi_df

    return_df = return_df.set_index(pd.DatetimeIndex(return_df['date_time_utc']))
    return return_df.between_time(start_date.time(), end_date.time()).reset_index(drop=True)

def getMmsiDf(df, mmsi):
    """Get DataFrame-data with one mmsi only. This is slow with large DataFrames and should therefore only be used with smaller DataFrames"""
    mmsi = np.int64(mmsi)
    return df.loc[df.mmsi == mmsi].reset_index(drop=True)


def getMmsiPairDf(df, mmsi1, mmsi2):
    """Get DataFrame-datapair with two mmsi's. This is slow with large DataFrames and should therefore only be used with smaller DataFrames"""
    mmsi1, mmsi2 = np.int64(mmsi1), np.int64(mmsi2)
    return df.loc[(df.mmsi == mmsi1) | (df.mmsi == mmsi2)].reset_index(drop=True)


def getMaxSpeed(df):
    """Get max speed of DataFrame in m/s"""
    return knots_to_mps(df.loc[df.sog != 102.3].sog.max())

def getMaxSpeedPair(df, mmsi1, mmsi2):
    """Get max speed of two specific mmsi's in DataFrame"""
    return knots_to_mps(df.loc[df.mmsi == mmsi1].sog.max())+knots_to_mps(df.loc[df.mmsi == mmsi2].sog.max())

@timing
def addDataToDf(df, dt):
   """Add interpolated data of a date in DataFrame, quite slow"""
   # it will not add unless inside time-span
   if len(df) < 2:
       return df

   if df.index[0] != 0:
       print("Index does not start with 0", df)

   if isinstance(df.at[0,'date_time_utc'], str):
       df.date_time_utc = pd.to_datetime(df.date_time_utc)

   date_min, date_max = df.at[0,'date_time_utc'], df['date_time_utc'].iloc[-1]
   start, stop = 0, int(df.lon.count()) - 1
   if isinstance(dt, str):
       tim = datetime.datetime.strptime(dt, '%H:%M:%S').time()
       if date_min.date() != date_max.date():
           print("ERROR date in getNumbericalData unclear")
       else:
           date = date_min
           date = date.replace(hour = tim.hour, minute = tim.minute, second = tim.second)
   else:
       date = dt
   if date_min >= date:
       return df
   if date_max <= date:
       return df
   else:   
       while (stop - start) > 1:
           mid = (start + stop) // 2
           date_check = df.at[mid, 'date_time_utc']
           if date_check > date:
               stop = mid
               continue
           if date_check < date:
               start = mid
               continue
           start = stop = mid

#    tmp_df = pd.DataFrame(columns=df.columns) # Fix this
#    tmp_df = pd.concat([tmp_df, df.iloc[[start]]], ignore_index=True)
   tmp_df = df.iloc[[start]]
   tmp_df = pd.concat([tmp_df, df.iloc[[stop]]], ignore_index=True)


   diff_time_dataPoints = (tmp_df['date_time_utc'].iloc[-1] - tmp_df.at[0,'date_time_utc']).total_seconds()

   if diff_time_dataPoints == 0:
       return df
   diff_time_search_and_first_point = (date - tmp_df.at[0,'date_time_utc']).total_seconds()
   diff = diff_time_search_and_first_point / diff_time_dataPoints

   lon = np.round((tmp_df['lon'].iloc[-1] - tmp_df['lon'].iloc[0]) * diff + tmp_df['lon'].iloc[0],5)
   lat = np.round((tmp_df['lat'].iloc[-1] - tmp_df['lat'].iloc[0]) * diff + tmp_df['lat'].iloc[0],4)
   if tmp_df['sog'].iloc[-1] == 102.3 or tmp_df['sog'].iloc[0] == 102.3:
       sog = 102.3
   else:
       sog = np.round((tmp_df['sog'].iloc[-1] - tmp_df['sog'].iloc[0]) * diff + tmp_df['sog'].iloc[0],1)

   if 'path' in df.columns.to_list():
       path = tmp_df.iat[0 if diff < 0.5 else 1,5]
       newData = [[tmp_df.at[0,'mmsi'], lon, lat, date, sog, path]]
       ret_df = pd.DataFrame(newData, index = [(stop-start)/2+start], columns = tmp_df.columns)
       df = pd.concat([df, ret_df], ignore_index = False)
    #    df = df.append(ret_df, ignore_index = False) # OLD
       df = df.sort_index().reset_index(drop=True)
   else:
       if tmp_df['heading'].iloc[-1] == 511 or tmp_df['heading'].iloc[0] == 511:
           heading = 511
       else:
           heading = np.round((tmp_df['heading'].iloc[-1] - tmp_df['heading'].iloc[0]) * diff + tmp_df['heading'].iloc[0],1)
       cog = np.round((tmp_df['cog'].iloc[-1] - tmp_df['cog'].iloc[0]) * diff + tmp_df['cog'].iloc[0],1)
       stat = tmp_df.iat[0 if diff < 0.5 else 1,7]
       msg = tmp_df.iat[0 if diff < 0.5 else 1,8]
       source = tmp_df.iat[0 if diff < 0.5 else 1,9]
       newData = [[tmp_df.iat[0,0], lon, lat, date, sog, cog, heading, stat, msg, source]]

   ret_df = pd.DataFrame(newData, index = [(stop-start)/2+start], columns = tmp_df.columns)
   df = pd.concat([df, ret_df], ignore_index = False)
#    df = df.append(ret_df, ignore_index = False) # OLD
   df = df.sort_index().reset_index(drop=True)
   del tmp_df, ret_df

   return df

@timing
def getLonLat(df, dt, generate_outside = False):
    """Get Lon and Lat of a DataFrame, interpolates"""

    if len(df) < 2:
        if df.at[0,'date_time_utc'] == dt:
            return df.at[0,'lon'], df.at[0,'lat']
        else:
            return -1.0,-1.0

    if not(isinstance(df.at[0,'date_time_utc'], datetime.datetime)):
        print("not datetime")
        df['date_time_utc'] = pd.to_datetime(df.date_time_utc)

    date_min, date_max = df.at[0,'date_time_utc'], df['date_time_utc'].iloc[-1]
    start, stop = 0,0

    if isinstance(dt, datetime.datetime):
        date = dt
    elif isinstance(dt, str):
        tim = datetime.datetime.strptime(dt, '%H:%M:%S').time()
        if date_min.date() != date_max.date():
            print("ERROR date in getNumbericalData unclear")
        else:
            date = date_min
            date = date.replace(hour = tim.hour, minute = tim.minute, second = tim.second)
    elif isinstance(dt,pd.Timestamp):
        date = pd.to_datetime(dt)

    if date_min > date:
        start, stop = 1,0
    elif date_max < date:
        start = int(df.lon.count())-1
        stop = start - 1
    else:   
        start, stop = 0, int(df.lon.count()) - 1
        while (stop - start) > 1:
            mid = (start + stop) // 2
            try:
                date_check = df.at[mid,'date_time_utc']
            except:
                print("Error i %s med mid %s" % (df.date_time_utc, mid))
            if date_check > date:
                stop = mid
                continue
            if date_check < date:
                start = mid
                continue
            start = stop = mid
            return df['lon'].iloc[mid], df['lat'].iloc[mid]
    try:
        # tmp_df = pd.DataFrame(columns=df.columns)
        # tmp_df = tmp_df.append(df.loc[start], ignore_index = True) # OLD
        tmp_df = df.loc[[start]]
        # tmp_df = pd.concat([tmp_df, df.loc[[start]]], ignore_index = True)
        tmp_df = pd.concat([tmp_df, df.loc[[stop]]], ignore_index = True)
        # tmp_df = tmp_df.append(df.loc[stop], ignore_index = True) # OLD
    except:
        print("Error with start = %i, stop = %i" % (start, stop))

    diff_time_dataPoints = (tmp_df.at[1,'date_time_utc'] - tmp_df.at[0,'date_time_utc']).total_seconds()
    if diff_time_dataPoints == 0:
        return df.at[start,'lon'], df.at[start,'lat']
    diff_time_search_and_first_point = (date - tmp_df.date_time_utc[0]).total_seconds()
    diff = diff_time_search_and_first_point / diff_time_dataPoints
    
    lat = np.round((tmp_df.at[1,'lat'] - tmp_df.at[0,'lat']) * diff + tmp_df.at[0,'lat'], 4)
    lon = np.round((tmp_df.at[1,'lon'] - tmp_df.at[0,'lon']) * diff + tmp_df.at[0,'lon'], 5)

    del tmp_df

    return lon, lat


def getLonLatMmsi(df, mmsi, tm):
    """Get lon lat of mmsi in DataFrame, slow and should not be used"""
    tmp_df = getMmsiDf(df, mmsi)
    lon, lat = getLonLat(tmp_df, tm)
    del tmp_df
    return lon,lat


def getMmsiList(df):
    """Get list of mmsis in DataFrame, slow and should not be used"""
    tmp_list = df.mmsi.drop_duplicates().drop_duplicates()
    return tmp_list.tolist()


@timing
def getDisToMeterSafe(lon1, lat1, lon2, lat2, **kwarg):
    """Get distance in meters between two lon lat coords, ~15% slower than its unsafe counterpart"""
    # in case the one of the parameters is not valid this is a safe version to use
    p = pi/180
    try:
        a = 0.5 - cos((lat2-lat1)*p)/2 + cos(lat1*p) * cos(lat2*p) * (1-cos((lon2-lon1)*p))/2
        return 12742 * asin(sqrt(a)) * 1000
    except:
        return 50000 

@timing
def getDisToMeter(lon1, lat1, lon2, lat2, **kwarg):
    """Get distance in meters between two lon lat coords, do not"""
    p = pi/180
    a = 0.5 - cos((lat2-lat1)*p)/2 + cos(lat1*p) * cos(lat2*p) * (1-cos((lon2-lon1)*p))/2
    return 12742 * asin(sqrt(a)) * 1000



def getDisMmsiMeter(df, mmsi1, mmsi2, tm):
    """Get distance between two mmsis at a specific time, not in use"""
    if len(df.mmsi.unique().tolist()) < 2:
        return 50000
    date_min, date_max = getDateRange(df, mmsi1, mmsi2)
    dt = date_min
    if isinstance(tm, str):
        if len(tm) < 10:
            tim = datetime.datetime.strptime(tm, '%H:%M:%S').time()
            dt = date_min
            dt = dt.replace(hour = tim.hour, minute = tim.minute, second = tim.second)
        else:
            dt = datetime.datetime.strptime(tm, '%Y-%m-%d %H:%M:%S')
    else:
        dt = pd.to_datetime(tm)
    date_min, date_max = getDateRange(df, mmsi1, mmsi2)
    if date_min > dt or date_max < dt:
        return 50000

    lon1, lat1 = getLonLatMmsi(df, mmsi1, dt)
    lon2, lat2 = getLonLatMmsi(df, mmsi2, dt)
    return getDisToMeter(lon1, lat1, lon2, lat2)

@timing
def getDateRange(df, mmsi1, mmsi2):
    """Get date range two mmsis have in common inside DataFrame"""
    df_m1 = df.loc[df.mmsi == mmsi1].reset_index(drop = True)
    df_m2 = df.loc[df.mmsi == mmsi2].reset_index(drop = True)

    date_min1 = df_m1.at[0, 'date_time_utc']
    date_min2 = df_m2.at[0, 'date_time_utc']
    date_max1 = df_m1['date_time_utc'].iloc[-1]
    date_max2 = df_m2['date_time_utc'].iloc[-1]

    if date_min1 <= date_min2:
        date_min = date_min2
    else:
        date_min = date_min1

    if date_max1 <= date_max2:
        date_max = date_max1
    else:
        date_max = date_max2

    del df_m1, df_m2
    return date_min, date_max

def filterOutlinersOfDf(df, mmsi1, mmsi2, rad):
    """Not in use"""
    mm = df.mmsi.unique().tolist()
    mm_keep = [mmsi1, mmsi2]
    for m in mm:
        if m in mm_keep:
            continue

        if checkIfInRadius(df, mmsi1, m, rad):
            mm_keep.append(m)
            continue

        if checkIfInRadius(df, mmsi2, m, rad):
            mm_keep.append(m)
            continue

    df = df[df['mmsi'].apply(lambda m: m in mm_keep)].reset_index(drop = True)
    return df

def checkIfInRadius(df, mmsi1, mmsi2, radius):
    """Check if two mmsis is whitin a radius of eachother"""
    if mmsi1 == mmsi2:
        return False
    dfMmsi1 = getMmsiDf(df, mmsi1)
    dfMmsi2 = getMmsiDf(df, mmsi2)
    if dfMmsi1.mmsi.count() == 0 or dfMmsi2.mmsi.count() == 0:
        return False
    date_min, date_max = getDateRange(df, mmsi1, mmsi2)
    dis = 50000
    vel_max = getMaxSpeedPair(df, mmsi1, mmsi2)  # relative max speed
    vel_max = vel_max if vel_max > 0 else 0.001
    while (date_min < date_max):
        lon1, lat1 = getLonLat(dfMmsi1, date_min)
        lon2, lat2 = getLonLat(dfMmsi2, date_min)
        dis = getDisToMeter(lon1, lat1, lon2, lat2)
        if dis <= radius:
            return True
        max_sec = (dis - radius) // vel_max
        if max_sec > 10:
            date_min = date_min + datetime.timedelta(0,max_sec)
        else:
            date_min = date_min + datetime.timedelta(0,5)

    del dfMmsi1, dfMmsi2
    return False

def getEnc(df, mmsi1, mmsi2, dis_range, dis_min):
    """Not in use"""
    dataPair = getMmsiPairDf(df, mmsi1, mmsi2)
    enc_dis_min, enc_date_min_dis = getNearDis(dataPair, mmsi1, mmsi2)
    if enc_dis_min > dis_min:
        print("Encounter not found, mid_dis:")
        print(enc_dis_min)
        return pd.DataFrame()
    return lookForEncByNearTime(
        dataPair,
        mmsi1,
        mmsi2,
        dis_range,
        enc_dis_min,
        enc_date_min_dis)


def lookForEncByNearTime(df, mmsi1, mmsi2, dis_range, date_nearest, res_sec=120):
    """Get an encounter between two boats starting and stopping a range between each other in a date"""
    date_min, date_max = getDateRange(df, mmsi1, mmsi2)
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
    date_min, date_max = getDateRange(df, mmsi1, mmsi2)
    vel_max = np.round(2 * getMaxSpeed(df), 0)  # relative max speed
    vel_max = np.maximum(vel_max, 1)

    while(date_end <= date_max and dis_end <= dis_range):
        tim = (dis_range - dis_end) // vel_max
        date_end = date_end + datetime.timedelta(0, tim if tim > res_sec else res_sec)
        if date_end > date_max:
            break
        dis_end = getDisMmsiMeter(df, mmsi1, mmsi2, date_end)

    while(date_start >= date_min and dis_start <= dis_range):
        tim = (dis_range - dis_start) // vel_max
        date_start = date_start - datetime.timedelta(0, tim if tim > res_sec else res_sec)
        if date_end > date_max:
            break
        dis_start = getDisMmsiMeter(df, mmsi1, mmsi2, date_start)
    return getTimeDf(df, date_start, date_end)




def findNearEncounterOfMmsi(df, mmsi):
    enc_nearest = 50000
    enc_dis = 50000
    enc_tim = datetime.time(0, 0, 0)
    enc_tim_nearest = datetime.time(0, 0, 0)
    b1 = mmsi
    boats = getMmsiList(df)
    for boat2 in boats:
        if b1 != boat2:
            enc_dis, enc_tim = getNearDis(df, b1, boat2)
            if enc_dis < enc_nearest:
                enc_nearest = enc_dis
                enc_tim_nearest = enc_tim
                b2 = boat2
                print("NEW BEST:")
                print(b1)
                print(b2)
                print(enc_nearest)
                print(enc_tim_nearest)
                if enc_nearest < 15:
                    return


def knots_to_mps(knots):
    return knots * 1.852 / 3.6


def plotBoatz2(df1, df2):
    boats = getMmsiList(df1)
    plt.subplot(1,2,1)
    for i in range(len(boats)):
        df_tmp = getMmsiDf(df1, boats[i])
        lat = df_tmp.lat.tolist()
        lon = df_tmp.lon.tolist()
        plt.plot(lon[0], lat[0], 'o',label = 'First point: ' + str(boats[i]))
        plt.plot(lon, lat, label=boats[i])

    boats = getMmsiList(df2)
    plt.subplot(1,2,2)
    for i in range(len(boats)):
        df_tmp = getMmsiDf(df2, boats[i])
        lat = df_tmp.lat.tolist()
        lon = df_tmp.lon.tolist()
        plt.plot(lon[0], lat[0], 'o',label = 'First point: ' + str(boats[i]))
        plt.plot(lon, lat, label=boats[i])
    plt.show()

def plotBoatz(df, highlight = [0], area = [0,0,0,0]):
    """Plot all boats of a DataFrame, can highlight specific mmsi"""
    def colorline(
        x, y, z=None, cmap=plt.get_cmap('copper'), norm=plt.Normalize(0.0, 1.0),
            linewidth=3, alpha=1.0):

        # Default colors equally spaced on [0,1]:
        if z is None:
            z = np.linspace(0.0, 1.0, len(x))

        # Special case if a single number:
        if not hasattr(z, "__iter__"):  # to check for numerical input -- this is a hack
            z = np.array([z])

        z = np.asarray(z)

        segments = make_segments(x, y)
        lc = mcoll.LineCollection(segments, array=z, cmap=cmap, norm=norm,
                                  linewidth=linewidth, alpha=alpha)

        ax = plt.gca()
        ax.add_collection(lc)

        return lc


    def make_segments(x, y):
        """
        Create list of line segments from x and y coordinates, in the correct format
        for LineCollection: an array of the form numlines x (points per line) x 2 (x
        and y) array
        """

        points = np.array([x, y]).T.reshape(-1, 1, 2)
        segments = np.concatenate([points[:-1], points[1:]], axis=1)
        return segments

    if highlight != [0]:
        print("Plotting boats with highlight:", highlight)
    highlight = [int(h) for h in highlight]
    mm = df.mmsi.unique().tolist()
    fig = plt.figure()
    ax = fig.add_subplot(1,1,1) 
    for m in mm:
        df_tmp = df[df['mmsi'] == m]
        lat = df_tmp.lat.tolist()
        lon = df_tmp.lon.tolist()
        if m in highlight:
            #ax.plot(lon, lat, '-o', linewidth=4, alpha=0.7)
            z = np.linspace(0, 1, len(lon))
            colorline(lon, lat, z, cmap=plt.get_cmap('jet'), linewidth=2)
            ax.plot(lon[0], lat[0], 'gD',label = 'First point: ' + str(m))
        else:
            ax.plot(lon, lat, label=m)
            ax.plot(lon[0], lat[0], 'o',label = 'First point: ' + str(m))
    if area != [0,0,0,0]:
        y_r = ax.get_ylim()
        y_min = (area[2] - y_r[0]) / (y_r[1] - y_r[0])
        y_max = (area[3] - y_r[0]) / (y_r[1] - y_r[0])
        ax.axvspan(area[0], area[1], ymin = y_min, ymax = y_max, ec ='blue', 
            color ='yellow', 
            alpha = 0.4)
        print(area)
    plt.show()

def plotBoatz2(df):
    fig, ax = plt.subplots(nrows=1, ncols=1, figsize=(14, 7))

    y_min = min(df['lat'].tolist())
    y_max = max(df['lat'].tolist())
    x_min = min(df['lon'].tolist())
    x_max = max(df['lon'].tolist())
    try:
        path = df['path'].tolist()
    except:
        path = [0]*len(df)
    from mpl_toolkits.basemap import Basemap
    m = Basemap(projection='merc',
            llcrnrlat=y_min,urcrnrlat=y_max,
            llcrnrlon=x_min,urcrnrlon=x_max,
            resolution='h', ax=ax)

    m.fillcontinents(color="#FFDDCC", lake_color='#DDEEFF')
    m.drawmapboundary(fill_color="#DDEEFF")
    m.drawcoastlines()

    p = 0
    x,y = m(df['lon'].to_list(), df['lat'].to_list())
    for i in range(len(path)): 
        if p == path[i]:
            col = 'red'
            s = 1
        else:
            p = path[i]
            col = 'blue'
            s = 5
        plt.scatter(x[i],y[i], marker = '.', color = col, s = s)

    plt.show()



