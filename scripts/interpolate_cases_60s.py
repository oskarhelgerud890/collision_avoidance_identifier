import pandas as pd
import numpy as np
from pathlib import Path

def merge_split_dfs(dfs_list, n_splits_df):
    combined_df = dfs_list[0].copy()
    previous_idx = 0

    for idx, df in enumerate(dfs_list[1:]):
        if df["sog"].eq(0.0).all():
            continue
        split_start_idx = df[df["sog"] != 0.0].index[0]
        combined_df.loc[previous_idx:split_start_idx-1] = dfs_list[idx - 1].loc[previous_idx:split_start_idx-1]
        previous_idx = split_start_idx

    combined_df.loc[split_start_idx:] = dfs_list[-1].loc[split_start_idx:]
    return combined_df


def main(filename, specific_month):
    script_path = Path(__file__).resolve()
    grandparent_folder = (script_path.parent).parent
    encounter_dir = grandparent_folder / "Data" / "Processing_files" / "Encounters" / filename

    month_directories = [d for d in encounter_dir.iterdir() if d.is_dir()]

    if specific_month != None:
        month_directories = [d for d in month_directories if d.name == specific_month]

    for month_directory in month_directories:
        month_dir_name = month_directory.name
        day_directories = [d for d in month_directory.iterdir() if d.is_dir()]
        for day_directory in day_directories:
            day_dir_name = day_directory.name
            encounter_files = [f for f in day_directory.iterdir() if f.suffix == '.csv']
            
            raw_encounters = []
            for file in encounter_files:
                file = str(file)
                if(("_info" in file) | ("60-sec" in file)):
                    continue
                else:
                    raw_encounters.append(file)
            
            dfs = []
            case_names = []
            
            for case in raw_encounters:
                case_name = Path(case).stem + ".csv" # 'Case - 01-01-2022, 08-03-37 - EA5SF.csv'
                interpolated_case_path = encounter_dir / month_dir_name / day_dir_name / f'{case_name[:-4]}-60-sec.csv'
                if not interpolated_case_path.exists():
                    case_names.append(case_name)
                    df = pd.read_csv(case, sep = ';')
                    dfs.append(df)

            for i,df in enumerate(dfs):
                start_time = pd.to_datetime(min(df['date_time_utc'])).replace(second=0)
                end_time = pd.to_datetime(max(df['date_time_utc'])).replace(second=0)
                timestamps = pd.Series(pd.date_range(start=start_time, end=end_time, freq='min'))
                mmsi = df["mmsi"].unique()

                interpolated_dfs = []
                for m in mmsi:
                    df_mmsi = df.loc[df["mmsi"] == m]
                    df_mmsi = df_mmsi.sort_values(by = "date_time_utc")
                    df_mmsi = df_mmsi.reset_index(drop = True)
                    df_mmsi['date_time_utc'] = pd.to_datetime(df_mmsi['date_time_utc'])
                    df_mmsi['time_diff'] = df_mmsi['date_time_utc'].diff().dt.total_seconds().div(60)
                    split_indices = df_mmsi.index[df_mmsi['time_diff'] > 6].tolist() # If there are more than 6 minutes between two consecutive timestamps, the data is split
                    split_dfs = np.split(df_mmsi, split_indices)
                    interpolated_split_dfs = []
                    for split_df in split_dfs:
            
                        # Prepare data for interpolation
                        df_to_interpolate = split_df[["date_time_utc", "lon", "lat", "sog", "cog"]].set_index('date_time_utc')
                        unaltered_timestamps = df_to_interpolate.index
                        if(len(df_to_interpolate) != len(df_to_interpolate.index.unique())):
                            df_to_interpolate = df_to_interpolate[~df_to_interpolate.index.duplicated(keep='first')]
                        df_to_interpolate = df_to_interpolate.reindex(timestamps, method='nearest')
                        
                        # Interpolate missing values for the numeric columns
                        interpolated_df = df_to_interpolate.interpolate(method='time', limit_direction='both')
                        
                        interpolated_df.reset_index(inplace=True)
                        interpolated_df.rename(columns={'index': 'date_time_utc'}, inplace=True)
                        interpolated_df['mmsi'] = m
                        interpolated_df['source'] = split_df.iloc[0]['data_source']
                        interpolated_df['nav_status'] = split_df.iloc[0]['nav_status']
                        
                        first_timestamp = unaltered_timestamps.min()
                        last_timestamp = unaltered_timestamps.max()

                        # Set SOG to 0.0 if no data exists before the first or after the last timestamp
                        interpolated_df.loc[~interpolated_df['date_time_utc'].isin(unaltered_timestamps) & 
                                            (interpolated_df['date_time_utc'] > last_timestamp), ['sog']] = 0.0
                        
                        interpolated_df.loc[~interpolated_df['date_time_utc'].isin(unaltered_timestamps) & 
                                            (interpolated_df['date_time_utc'] < first_timestamp), ['sog']] = 0.0
                        if interpolated_df["sog"].eq(0.0).all():
                            continue
                        # Append to final list
                        interpolated_split_dfs.append(interpolated_df)

                    n_splits_df = len(interpolated_split_dfs)
                    if(n_splits_df > 1):
                        merged_df = merge_split_dfs(interpolated_split_dfs, n_splits_df)
                        interpolated_dfs.append(merged_df)
                    else:
                        interpolated_dfs.append(interpolated_df)

                final_df = pd.concat(interpolated_dfs, ignore_index=True)
                final_df.to_csv(encounter_dir / month_dir_name / day_dir_name / f'{case_names[i][:-4]}-60-sec.csv', index=False, sep=";")