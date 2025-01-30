import pandas as pd
import numpy as np
from pathlib import Path

def extrapolate_position(last_lon, last_lat, cog, sog, dt):
    """
    Extrapolates the vessel position based on COG (Course Over Ground) and SOG (Speed Over Ground).
    
    :param last_lon: Last known longitude
    :param last_lat: Last known latitude
    :param cog: Course Over Ground in degrees
    :param sog: Speed Over Ground in knots
    :param dt: Time difference in seconds
    :return: New estimated (longitude, latitude)
    """
    # Convert speed from knots to meters per second (1 knot = 0.514444 m/s)
    sog_mps = sog * 0.514444

    # Distance traveled in meters
    distance = sog_mps * dt

    # Convert course to radians
    cog_rad = np.radians(cog)

    # Approximate displacement using simple navigation formulas
    delta_lon = (distance / 111320) * np.cos(cog_rad)  # Approx. meters per degree longitude
    delta_lat = (distance / 110540) * np.sin(cog_rad)  # Approx. meters per degree latitude

    new_lon = last_lon + delta_lon
    new_lat = last_lat + delta_lat

    return new_lon, new_lat

def main(filename, specific_month):
    script_path = Path(__file__).resolve()
    grandparent_folder = (script_path.parent).parent
    encounter_dir = grandparent_folder / "Data" / "Processing_files" / "Encounters" / filename

    month_directories = [d for d in encounter_dir.iterdir() if d.is_dir()]

    if specific_month is not None:
        month_directories = [d for d in month_directories if d.name == specific_month]

    for month_directory in month_directories:
        month_dir_name = month_directory.name
        day_directories = [d for d in month_directory.iterdir() if d.is_dir()]
        
        for day_directory in day_directories:
            day_dir_name = day_directory.name

            AIS_file = grandparent_folder / "Data" / "AIS_data" / filename / month_dir_name / f"{day_dir_name}.csv"
            ais_df = pd.read_csv(AIS_file, sep=';', parse_dates=['date_time_utc'], usecols=['date_time_utc', 'lon', 'lat', 'sog', 'cog', 'mmsi', 'data_source', 'nav_status'])

            encounter_files = [f for f in day_directory.iterdir() if f.suffix == '.csv']
            
            raw_encounters = []
            for file in encounter_files:
                if (("_info" in file.name) or ("60-sec" in file.name)):
                    continue
                else:
                    raw_encounters.append(file)
            
            for case_ in raw_encounters:
                case_name = case_.name 
                interpolated_case_path = encounter_dir / month_dir_name / day_dir_name / f'{case_name[:-4]}-60-sec.csv'

                if interpolated_case_path.exists():
                    continue
                
                case_df = pd.read_csv(case_, sep=';')

                start_time = pd.to_datetime(min(case_df['date_time_utc'])).replace(second=0)
                end_time = pd.to_datetime(max(case_df['date_time_utc'])).replace(second=0)

                timestamps = pd.Series(pd.date_range(start=start_time, end=end_time, freq='min'))
                mmsi = case_df["mmsi"].unique()

                interpolated_dfs = []

                for m in mmsi:
                    vessel_ais_df = ais_df.loc[ais_df["mmsi"] == m]
                    vessel_ais_df = vessel_ais_df.sort_values(by="date_time_utc")

                    if vessel_ais_df.empty or max(vessel_ais_df['sog']) < 0.1:
                        continue
                    
                    # Compute average sampling time (dt)
                    vessel_ais_df['dt'] = vessel_ais_df['date_time_utc'].diff().dt.total_seconds()
                    dt = vessel_ais_df['dt'].mean(skipna=True)
                    vessel_ais_df = vessel_ais_df.drop(columns=['dt'])

                    # Handle Extrapolation for Start Time
                    if min(vessel_ais_df['date_time_utc']) > start_time:
                        last_entry = vessel_ais_df.iloc[0]
                        last_lon, last_lat = last_entry['lon'], last_entry['lat']
                        cog, sog = last_entry['cog'], last_entry['sog']

                        new_lon, new_lat = extrapolate_position(last_lon, last_lat, cog, sog, dt)
                        new_entry = last_entry.copy()
                        new_entry['date_time_utc'] = start_time
                        new_entry['lon'] = new_lon
                        new_entry['lat'] = new_lat
                        vessel_ais_df = pd.concat([pd.DataFrame([new_entry]), vessel_ais_df], ignore_index=True)

                    # Handle Extrapolation for End Time
                    if max(vessel_ais_df['date_time_utc']) < end_time:
                        last_entry = vessel_ais_df.iloc[-1]
                        last_lon, last_lat = last_entry['lon'], last_entry['lat']
                        cog, sog = last_entry['cog'], last_entry['sog']

                        new_lon, new_lat = extrapolate_position(last_lon, last_lat, cog, sog, dt)
                        new_entry = last_entry.copy()
                        new_entry['date_time_utc'] = end_time
                        new_entry['lon'] = new_lon
                        new_entry['lat'] = new_lat
                        vessel_ais_df = pd.concat([vessel_ais_df, pd.DataFrame([new_entry])], ignore_index=True)

                    # Interpolation
                    vessel_ais_df = vessel_ais_df.set_index("date_time_utc")
                    vessel_ais_df = vessel_ais_df[~vessel_ais_df.index.duplicated(keep='first')]
                    vessel_ais_df = vessel_ais_df.reindex(timestamps, method="nearest")
                    vessel_ais_df[['lon', 'lat', 'sog', 'cog']] = vessel_ais_df[['lon', 'lat', 'sog', 'cog']].interpolate(method='linear')  # Linear interpolation
                    vessel_ais_df = vessel_ais_df.infer_objects(copy=False)

                    # Reset index after interpolation
                    vessel_ais_df = vessel_ais_df.reset_index()
                    vessel_ais_df.rename(columns={'index': 'date_time_utc'}, inplace=True)

                    # Get the first non-zero entry for mmsi, data_source, and nav_status
                    first_valid_mmsi = vessel_ais_df.loc[vessel_ais_df['mmsi'] > 0, 'mmsi'].astype(int).iloc[0] if any(vessel_ais_df['mmsi'] > 0) else 0
                    first_valid_data_source = vessel_ais_df.loc[vessel_ais_df['data_source'].notna(), 'data_source'].iloc[0] if any(vessel_ais_df['data_source'].notna()) else 'Unknown'
                    first_valid_nav_status = vessel_ais_df.loc[vessel_ais_df['nav_status'] > 0, 'nav_status'].astype(int).iloc[0] if any(vessel_ais_df['nav_status'] > 0) else 0


                    # Assign the first non-zero value to all rows
                    vessel_ais_df['mmsi'] = first_valid_mmsi
                    vessel_ais_df['data_source'] = first_valid_data_source
                    vessel_ais_df['nav_status'] = first_valid_nav_status
                    vessel_ais_df['sog'] = vessel_ais_df['sog'].astype(np.float16)
                    vessel_ais_df['cog'] = vessel_ais_df['cog'].astype(np.float16)

                    # Store interpolated data
                    interpolated_dfs.append(vessel_ais_df)

                if interpolated_dfs:
                    final_interpolated_df = pd.concat(interpolated_dfs, ignore_index=True)
                    output_file = encounter_dir / month_dir_name / day_dir_name / f'{case_name[:-4]}-60-sec.csv'
                    final_interpolated_df.to_csv(output_file, sep=';', index=False)
