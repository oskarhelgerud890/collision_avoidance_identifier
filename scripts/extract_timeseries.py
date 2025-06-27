import pandas as pd
from pathlib import Path
import numpy as np  
import pyproj
import time
import sys



def extrapolate_position_dynamic(vessel_ais_df, target_time):
    """
    Extrapolates vessel position using the average change in latitude and longitude over the last 3 interpolated time steps.
    
    :param vessel_ais_df: DataFrame containing vessel positions sorted by date_time_utc
    :param target_time: The timestamp to extrapolate to
    :return: (new_lon, new_lat) - The estimated position
    """
    if len(vessel_ais_df) < 3:
        return vessel_ais_df.iloc[-1]['lon'], vessel_ais_df.iloc[-1]['lat']  # Not enough data to extrapolate

    # Select last 3 timestamps with known positions
    last_3 = vessel_ais_df.iloc[-3:].copy()

    # Compute time differences
    last_3['dt'] = last_3['date_time_utc'].diff().dt.total_seconds()

    # Compute lon and lat differences
    last_3['delta_lon'] = last_3['lon'].diff()
    last_3['delta_lat'] = last_3['lat'].diff()

    # Compute average rate of change (degrees per second)
    avg_rate_lon = last_3['delta_lon'].iloc[1:].mean() / last_3['dt'].iloc[1:].mean()
    avg_rate_lat = last_3['delta_lat'].iloc[1:].mean() / last_3['dt'].iloc[1:].mean()

    # Time difference for extrapolation
    last_time = vessel_ais_df.iloc[-1]['date_time_utc']
    dt_extrapolate = (target_time - last_time).total_seconds()

    # Predict new longitude and latitude
    new_lon = vessel_ais_df.iloc[-1]['lon'] + (avg_rate_lon * dt_extrapolate)
    new_lat = vessel_ais_df.iloc[-1]['lat'] + (avg_rate_lat * dt_extrapolate)

    return new_lon, new_lat

def knot2mps(knot):
    return knot * 0.514444

def remove_edge_duplicates(df):
    """
    Removes duplicate rows at the start and end of a DataFrame while preserving the datetime index.
    When data is missing at resampling rows is duplicated, this function will keep the last occurrence 
    at the start and the first occurrence at the end.
    """

    # Convert to NumPy for efficient row comparisons
    lon_lat_values = df[['lon', 'lat']].to_numpy()

    # Identify the start duplicates (keep the last occurrence)
    start_idx = df.index[0]  # Default to first row
    for i in range(len(df) - 1):
        if not np.array_equal(lon_lat_values[i], lon_lat_values[i + 1]):
            break
        start_idx = df.index[i + 1]  # Keep the last duplicate

    # Identify the end duplicates (keep the first occurrence)
    end_idx = df.index[-1]  # Default to last row
    for i in range(len(df) - 1, 0, -1):
        if not np.array_equal(lon_lat_values[i], lon_lat_values[i - 1]):
            break
        end_idx = df.index[i - 1]  # Keep the first duplicate

    # Keep only the valid range
    return df.loc[start_idx:end_idx]

def resample(df, timestamps):
    """
    Resamples the AIS data to a specified set of timestamps, interpolating missing values.
    If data is missing at the start or end of the time series, it will extrapolate based 
    on the last known states.
    """
    
    df = df.sort_values(by="date_time_utc").reset_index(drop=True)

    num_ais_msg_in_timeframe = df[(df['date_time_utc'] >= min(timestamps)) & (df['date_time_utc'] <= max(timestamps))].shape[0]

    if df.empty or (num_ais_msg_in_timeframe < 3):
        return None
                    
    # Interpolation
    df = df.set_index("date_time_utc")
    df = df[~df.index.duplicated(keep='first')]
    df = df.reindex(timestamps, method="nearest")
    df[['lon', 'lat', 'sog', 'cog']] = df[['lon', 'lat', 'sog', 'cog']].interpolate(method='linear')  # Linear interpolation
    df = df.infer_objects(copy=False)

    # Remove duplicated rows at the start and end
    df = remove_edge_duplicates(df)

    # Reset index after interpolation
    df = df.reset_index()
    df.rename(columns={'index': 'date_time_utc'}, inplace=True)

    # Handle Extrapolation for Missing Data
    missing_timestamps = timestamps[~timestamps.isin(df['date_time_utc'])]

    # Identify missing timestamps before and after existing data
    missing_before = missing_timestamps[missing_timestamps < min(df['date_time_utc'])]
    missing_after = missing_timestamps[missing_timestamps > max(df['date_time_utc'])]
                    
    # Backward Extrapolation (for timestamps before first known position)
    for ts in sorted(missing_before, reverse=True):  # Reverse order to start from the closest known point
        if len(df) >= 3:  # Ensure we have at least 3 points for trend estimation
            new_lon, new_lat = extrapolate_position_dynamic(df.iloc[:3], ts)  # Use first 3 points
            new_entry = df.iloc[0].copy()  # Copy first known row
            new_entry['date_time_utc'] = ts
            new_entry['lon'] = new_lon
            new_entry['lat'] = new_lat
            df = pd.concat([pd.DataFrame([new_entry]), df], ignore_index=True)
                    
    # Forward Extrapolation (for timestamps after last known position)
    for ts in sorted(missing_after):  # Process in order from first missing to last
        if len(df) >= 3:  # Ensure we have at least 3 points for trend estimation
            new_lon, new_lat = extrapolate_position_dynamic(df.iloc[-3:], ts)  # Use last 3 points
            new_entry = df.iloc[-1].copy()  # Copy last known row
            new_entry['date_time_utc'] = ts
            new_entry['lon'] = new_lon
            new_entry['lat'] = new_lat
            df = pd.concat([df, pd.DataFrame([new_entry])], ignore_index=True)
                    
    # Final sorting to ensure order
    df = df.sort_values(by="date_time_utc")

    return df

# Define the UTM projection for Oslo, Norway (Zone 32N, EPSG:25832)
utm_proj = pyproj.Proj(proj="utm", zone=32, ellps="WGS84", datum="WGS84", south=False)

def geodetic_to_ned(lon, lat, lon0, lat0):
    """
    Converts geodetic coordinates (longitude, latitude) to NED (North-East-Down)
    coordinates relative to a given anchor (lon0, lat0) using the UTM projection.
    """

    # Convert lat/lon to UTM coordinates
    e0, n0 = utm_proj(lon0, lat0)  # anchor UTM coordinates
    e, n = utm_proj(lon, lat)      # Target UTM coordinates

    # Compute NED coordinates
    N = n - n0  # North
    E = e - e0  # East

    return N, E

def normalize_pi(angle):
    """
    :param angle: Angle in radians
    :type angle: float
    :return: Angle in radians normalized to [-pi, pi)
    """
    if np.isnan(angle):
        return np.nan
    return (angle + np.pi) % (2 * np.pi) - np.pi

def anchor_point(manual, lon0=None, lat0=None, sit_files=None):
    """
    Determines the anchor point for the NED coordinate system.
    """
    if not manual:
        print("Calculating NED anchor point...")
        lon = []
        lat = []
        for key, df in sit_files.items():
            if df.empty:
                continue
            lon.extend(df["own_cpa_lon"].tolist())
            lon.extend(df["obst_cpa_lon"].tolist())
            lat.extend(df["own_cpa_lat"].tolist())
            lat.extend(df["obst_cpa_lat"].tolist())
        lon0 = np.mean(lon)
        lat0 = np.mean(lat)
        print(f'NED anchor point calculated to: lon:{lon0}, lat:{lat0}')
    return lon0, lat0


def main(filename, params, specific_month):
    minutes_before = params["minutes_before"] # minutes
    sample_time = params["sample_time"] # seconds
    root_path = Path(__file__).resolve().parent.parent

    situation_types = ["HO", "CRSO", "CRGW", "OTSO", "OTGW"]
    base_path = root_path / "Data" / "Output_data" / "Identified_encounters" / filename
    if specific_month != None:
        read_csv = lambda sit: pd.read_csv(base_path / f'{sit}_{specific_month}.csv', sep=";")
    else:
        read_csv = lambda sit: pd.read_csv(base_path / f'{sit}.csv', sep=";")
    sit_files = {sit: read_csv(sit) for sit in situation_types}
    
    ais_path = root_path / "Data" / "AIS_data" / filename
    ais_subdirs = [d for d in ais_path.iterdir() if d.is_dir()]

    ais_paths = {}
    ais_data_save = {}
    for ais_dir in ais_subdirs:
        ais_paths[ais_dir.stem] = {csv_file.stem.split("-")[-1].split(".")[0]: csv_file for csv_file in ais_dir.glob("*.csv")}

    lon0, lat0 = anchor_point(
        manual= params["manual_anchor_point"],
        lon0= params["anchor_point_longitude"],
        lat0= params["anchor_point_latitude"],
        sit_files=sit_files    
    )

    timeseries_formatted = {}
    for key, df in sit_files.items():
        sit_id = 0
        df["date_cpa"] = pd.to_datetime(df["date_cpa"])
        timeseries = []
        for index, row in df.iterrows():
            date_time_cpa = row["date_cpa"]
            start_time = date_time_cpa - pd.Timedelta(minutes=minutes_before)
            timestamps = pd.Series(pd.date_range(start=start_time, end=date_time_cpa, freq=f'{sample_time}s'))
            
            # Check if the AIS data for the start time and CPA time is available 
            if date_time_cpa.date() == start_time.date():
                if start_time.strftime("%Y%m%d") not in ais_data_save.keys():
                    ais_data = pd.read_csv(ais_paths[start_time.strftime("%Y%m")][start_time.strftime("%d")], sep=";", usecols=["mmsi", "date_time_utc", "lon", "lat", "sog", "cog"])
                else:
                    ais_data = ais_data_save[start_time.strftime("%Y%m%d")]
            else:
                if start_time.strftime("%Y%m%d") not in ais_data_save.keys():
                    ais_data_1 = pd.read_csv(ais_paths[start_time.strftime("%Y%m")][start_time.strftime("%d")], sep=";", usecols=["mmsi", "date_time_utc", "lon", "lat", "sog", "cog"])
                else:
                    ais_data_1 = ais_data_save[start_time.strftime("%Y%m%d")]
                if date_time_cpa.strftime("%Y%m%d") not in ais_data_save.keys():
                    ais_data_2 = pd.read_csv(ais_paths[date_time_cpa.strftime("%Y%m")][date_time_cpa.strftime("%d")], sep=";", usecols=["mmsi", "date_time_utc", "lon", "lat", "sog", "cog"])
                else:
                    ais_data_2 = ais_data_save[date_time_cpa.strftime("%Y%m%d")]
                ais_data = pd.concat([ais_data_1, ais_data_2])
            ais_data["date_time_utc"] = pd.to_datetime(ais_data["date_time_utc"])

            own_data = ais_data[ais_data["mmsi"] == row["own_mmsi"]]
            obst_data = ais_data[ais_data["mmsi"] == row["obst_mmsi"]]

            own_data_resampled = resample(own_data, timestamps)
            if(own_data_resampled is None):
                continue
            obst_data_resampled = resample(obst_data, timestamps)
            if(obst_data_resampled is None):
                continue
            
            case_df = pd.DataFrame({
                "t": list(range(0, len(own_data_resampled))),
                "id": [sit_id] * len(own_data_resampled),
                "case": [row["case"]] * len(own_data_resampled),
                "own_mmsi": [row["own_mmsi"]] * len(own_data_resampled),
                "obst_mmsi": [row["obst_mmsi"]] * len(own_data_resampled),
                "lon_own": own_data_resampled["lon"].values,
                "lat_own": own_data_resampled["lat"].values,
                "lon_obst": obst_data_resampled["lon"].values,
                "lat_obst": obst_data_resampled["lat"].values,
                "cog_own": own_data_resampled["cog"].values,
                "cog_obst": obst_data_resampled["cog"].values,
                "sog_own": own_data_resampled["sog"].values,
                "sog_obst": obst_data_resampled["sog"].values,
            })
            sog_mps_own = knot2mps(own_data_resampled["sog"])
            cog_rad_own = np.deg2rad(own_data_resampled["cog"])
            sog_mps_obst = knot2mps(obst_data_resampled["sog"])
            cog_rad_obst = np.deg2rad(obst_data_resampled["cog"])

            case_df["dN_own"] = sog_mps_own * np.cos(cog_rad_own)
            case_df["dE_own"] = sog_mps_own * np.sin(cog_rad_own)
            case_df["dN_obst"] = sog_mps_obst * np.cos(cog_rad_obst)
            case_df["dE_obst"] = sog_mps_obst * np.sin(cog_rad_obst)

            
            case_df["N_own"], case_df["E_own"] = geodetic_to_ned(own_data_resampled["lon"], own_data_resampled["lat"], lon0, lat0)
            case_df["N_obst"], case_df["E_obst"] = geodetic_to_ned(obst_data_resampled["lon"], obst_data_resampled["lat"], lon0, lat0)

            case_df["beta_angle"]  = case_df[["N_obst", "E_obst", "N_own", "E_own", "cog_own"]].apply(lambda row: normalize_pi(normalize_pi(np.arctan2(row["E_obst"] - row["E_own"], row["N_obst"] - row["N_own"])) - np.deg2rad(row["cog_own"])), axis=1)
            case_df["alpha_angle"] = case_df[["N_obst", "E_obst", "N_own", "E_own", "cog_obst"]].apply(lambda row: normalize_pi(normalize_pi(np.arctan2(row["E_own"] - row["E_obst"], row["N_own"] - row["N_obst"])) - np.deg2rad(row["cog_obst"])), axis=1)

            sit_id += 1
            timeseries.append(case_df)

            sys.stdout.flush()
            sys.stdout.write("Working %s encounter %s/%s        \r" % (key,index+1, len(df)))

        timeseries_formatted[key] = pd.concat(timeseries)


    output_path = root_path / "Data" / "Output_data" / "Encounter_timeseries" / filename
    path_suffix = f'_{specific_month}' if specific_month != None else ""
    if not output_path.exists():
        output_path.mkdir(parents=True, exist_ok=True)
    for key, value in timeseries_formatted.items():
        value.to_csv(output_path / f'{key+path_suffix}_timeseries_{minutes_before}min_beforeCPA_{sample_time}s_sampling.csv', index=False, sep=';')

        