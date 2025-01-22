import pandas as pd

df1 = pd.read_csv('C:\\temp\\MossHorten_original\\Filtrert\\202301\\202301.csv', sep = ',')
df2 = pd.read_csv('C:\\temp\\MossHorten_original\\Filtrert\\202302\\202302.csv', sep = ',')
df3 = pd.read_csv('C:\\temp\\MossHorten_original\\Filtrert\\202303\\202303.csv', sep = ',')
df4 = pd.read_csv('C:\\temp\\MossHorten_original\\Filtrert\\202304\\202304.csv', sep = ',')
df5 = pd.read_csv('C:\\temp\\MossHorten_original\\Filtrert\\202305\\202305.csv', sep = ',')
df6 = pd.read_csv('C:\\temp\\MossHorten_original\\Filtrert\\202306\\202306.csv', sep = ',')
df7 = pd.read_csv('C:\\temp\\MossHorten_original\\Filtrert\\202307\\202307.csv', sep = ',')
df8 = pd.read_csv('C:\\temp\\MossHorten_original\\Filtrert\\202308\\202308.csv', sep = ',')
df9 = pd.read_csv('C:\\temp\\MossHorten_original\\Filtrert\\202309\\202309.csv', sep = ',')
df10 = pd.read_csv('C:\\temp\\MossHorten_original\\Filtrert\\202310\\202310.csv', sep = ',')
df11 = pd.read_csv('C:\\temp\\MossHorten_original\\Filtrert\\202311\\202311.csv', sep = ',')
df12 = pd.read_csv('C:\\temp\\MossHorten_original\\Filtrert\\202312\\202312.csv', sep = ',')

df = pd.concat([df1, df2, df3, df4, df5, df6, df7, df8, df9, df10, df11, df12]).reset_index(drop = True)

ship_info = pd.DataFrame(columns = ["mmsi", "imo", "name", "callsign", "length", "width", "type", "date_min", "date_max"])

for mmsi in df["mmsi"].unique():
    df_mmsi = df.loc[df["mmsi"] == mmsi]
    df_mmsi["date_time_utc"] = pd.to_datetime(df_mmsi["date_time_utc"])
    df_mmsi = df_mmsi.sort_values(by = "date_time_utc")
    date_min = df_mmsi["date_time_utc"].min().date()
    date_max = df_mmsi["date_time_utc"].max().date()
    callsign = df_mmsi["callsign"].iloc[0]
    length = df_mmsi["length"].iloc[0]
    width = df_mmsi["draught"].iloc[0]
    type_name = df_mmsi["ship_type"].iloc[0]
    imo = df_mmsi["imo"].iloc[0]
    name = df_mmsi["ship_name"].iloc[0]
    row = pd.DataFrame({"mmsi": mmsi, "imo": imo, "name": name, "callsign": callsign, "length": length, "width": width, "type": type_name, "date_min": date_min, "date_max": date_max}, index = [0])
    ship_info = pd.concat([ship_info,row]).reset_index(drop = True)

ship_info.to_csv(f'C:/temp/encs/full_shipdata.csv', index=False)


    
