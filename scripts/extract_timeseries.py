import pandas as pd
from pathlib import Path

def extract_encounter_files(path):
    return [file for file in path.rglob("*.csv")]

def main(filename, params, specific_month):
    script_path = Path(__file__).resolve()
    grandparent_folder = (script_path.parent).parent
    output_path = grandparent_folder / "Data" / "Output_data" / "Identified_encounters" / filename

    output_files = list(output_path.glob('*'))

    if(specific_month != None):
        encounter_folder = grandparent_folder / "Data" / "Processing_files" / "Encounters" / filename / specific_month
        encounter_files = extract_encounter_files(encounter_folder)
    else:
        encounter_folder = grandparent_folder / "Data" / "Processing_files" / "Encounters" / filename
        encounter_files = extract_encounter_files(encounter_folder)

    if(len(encounter_files) == 0):
        print("No encounter files found")
        return

    if(not params["interpolated_samples"]):
        AIS_folder = grandparent_folder / "Data" / "AIS_data" / filename
        ais_dirs = [d for d in AIS_folder.iterdir() if d.is_dir()]
        ais_files = [f for d in ais_dirs for f in d.glob('*.csv')]


    for file in output_files:
        encounter_type = file.name.replace(".csv", "")
        df = pd.read_csv(file, sep=';')
        df['date_cpa'] = pd.to_datetime(df['date_cpa'], errors='coerce')
            
        for index, row in df.iterrows():
            case_ = row['case']
            ownship_mmsi = row['own_mmsi']
            obstship_mmsi = row['obst_mmsi']

            start_idx = row['start_idx']
            stop_idx = row['stop_idx']

            interpolated_encounter = next((encounter for encounter in encounter_files if case_ + "-60-sec.csv" in encounter.name), None)
            encounter_df = pd.read_csv(interpolated_encounter, sep=';')
            encounter_df['date_time_utc'] = pd.to_datetime(encounter_df['date_time_utc'])

            ownship_df = encounter_df.loc[encounter_df['mmsi'] == ownship_mmsi]
            obstship_df = encounter_df.loc[encounter_df['mmsi'] == obstship_mmsi]

            encounter_start_time = ownship_df.iloc[start_idx]['date_time_utc']
            encounter_end_time = ownship_df.iloc[stop_idx]['date_time_utc']
            encounter_YYYYMMDD = row["date_cpa"].strftime("%Y-%m-%d")
            
            if(params["interpolated_samples"]):
                ownship_df_encounter = ownship_df.iloc[start_idx:stop_idx+1]
                obstship_df_encounter = obstship_df.iloc[start_idx:stop_idx+1]
                ownship_df_encounter['alpha_angle'] = [float(x) for x in row['alpha_list'].strip("[]").split()]
                obstship_df_encounter['alpha_angle'] = [float(x) for x in row['alpha_list'].strip("[]").split()]
                ownship_df_encounter['beta_angle'] = [float(x) for x in row['beta_list'].strip("[]").split()]
                obstship_df_encounter['beta_angle'] = [float(x) for x in row['beta_list'].strip("[]").split()]
                ownship_df_encounter['ownship'] = True
                obstship_df_encounter['ownship'] = False
                encounter_timeseries = pd.concat([ownship_df_encounter, obstship_df_encounter])
            else:

                ais_file = next((ais_file for ais_file in ais_files if encounter_YYYYMMDD in ais_file.name), None)
                ais_df = pd.read_csv(ais_file, sep=';', parse_dates=['date_time_utc'])

                ownship_ais_df = ais_df.loc[ais_df['mmsi'] == ownship_mmsi]
                obstship_ais_df = ais_df.loc[ais_df['mmsi'] == obstship_mmsi]

                own_encounter_timeseries = ownship_ais_df.loc[(ownship_ais_df['date_time_utc'] >= encounter_start_time) & (ownship_ais_df['date_time_utc'] <= encounter_end_time)]
                obst_encounter_timeseries = obstship_ais_df.loc[(obstship_ais_df['date_time_utc'] >= encounter_start_time) & (obstship_ais_df['date_time_utc'] <= encounter_end_time)]
                own_encounter_timeseries['ownship'] = True
                obst_encounter_timeseries['ownship'] = False
                encounter_timeseries = pd.concat([own_encounter_timeseries, obst_encounter_timeseries])
            
            encounter_YYYYMM = row["date_cpa"].strftime("%Y%m")
            encounter_filename = f"{encounter_type}_{case_}_{ownship_mmsi}_{obstship_mmsi}.csv"
            output_file = grandparent_folder / "Data" / "Output_data" / "Encounter_timeseries" / filename / encounter_YYYYMM / encounter_type / encounter_filename
            encounter_YYYY = row["date_cpa"].strftime("%Y")
            output_file.parent.mkdir(parents=True, exist_ok=True)
            encounter_timeseries.to_csv(output_file, sep=';', index=False)
                