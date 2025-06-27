import Scripts.animate_60s_case as animate_60s_case
import pandas as pd
from pathlib import Path

def main(filename, encounter_type, fullscreen, specific_month):
    root_path = ((Path(__file__).resolve().parent).parent).parent
    if specific_month != None:
        output_path = root_path / "Data" / "Output_data" / "Identified_encounters" / filename / f'{encounter_type}_{specific_month}.csv'
    else:
        output_path = root_path / "Data" / "Output_data" / "Identified_encounters" / filename / f'{encounter_type}.csv'

    if not output_path.exists():
        print(f'No {encounter_type} cases found for {filename}')
        return

    df = pd.read_csv(output_path, sep=";")

    for i, row in df.iterrows():
        print(f'Case: {row["case"]}\t {i+1}/{len(df)}')
        case_ID = row["case"]
        ownship_mmsi = row["own_mmsi"]
        obst_mmsi = row["obst_mmsi"]
        start_idx = row["start_idx"]
        stop_idx = row["stop_idx"]
        animate_60s_case.main(filename, case_ID, ownship_mmsi, obst_mmsi, start_idx, stop_idx, fullscreen)