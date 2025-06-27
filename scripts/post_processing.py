import pandas as pd
import os
from pathlib import Path
from datetime import datetime, timedelta

OP = -3.0  # Obstacle passed
OTGW = -2.0  # Overtaking situation - own ship is give way vessel
CRGW = -1.0  # Crossing situation - own ship is give way vessel
NAR = 0.0  # No applicable rules
CRSO = 1.0  # Crossing situation - own ship is stand on vessel
OTSO = 2.0  # Overtaking situation - own ship is stand on vessel
HO = 3.0  # Head on situation

def sort_cases(files):
    cases = {
    "HO":[],
    "CRGW":[],
    "CRSO":[],
    "OTGW":[],
    "OTSO":[],
    }

    for params in files:
        try:
            df = pd.read_csv(params, sep=';', encoding='utf-8')
        except:
            continue
        if(len(df) < 1):
            continue
        for index, row in df.iterrows():
            if(row["single_COLREG_type"] == False):
                continue
            if (row["COLREG"] == HO):
                cases["HO"].append(row)
            elif (row["COLREG"] == CRGW):
                cases["CRGW"].append(row)
            elif (row["COLREG"] == CRSO):
                cases["CRSO"].append(row)
            elif (row["COLREG"] == OTGW):
                cases["OTGW"].append(row)
            elif (row["COLREG"] == OTSO):
                cases["OTSO"].append(row)
    
    HO_df = pd.DataFrame(cases["HO"])
    CRGW_df = pd.DataFrame(cases["CRGW"])
    CRSO_df = pd.DataFrame(cases["CRSO"])
    OTGW_df = pd.DataFrame(cases["OTGW"])
    OTSO_df = pd.DataFrame(cases["OTSO"])


    HO_df.reset_index(drop=True, inplace=True)
    CRGW_df.reset_index(drop=True, inplace=True)
    CRSO_df.reset_index(drop=True, inplace=True)
    OTGW_df.reset_index(drop=True, inplace=True)
    OTSO_df.reset_index(drop=True, inplace=True)

    return HO_df, CRGW_df, CRSO_df, OTGW_df, OTSO_df

def is_within_two_minutes(date1, date2):
    """Check if two datetime objects are within 2 minutes of each other."""
    return abs((date1 - date2).total_seconds()) <= 120

def remove_duplicates(df):
    # Convert "date_cpa" to datetime for comparison
    df['date_cpa'] = pd.to_datetime(df['date_cpa'], format="%Y-%m-%d %H:%M:%S")
    
    # Normalize the pair of mmsi columns for comparison
    df['pair'] = df.apply(lambda row: tuple(sorted([row['own_mmsi'], row['obst_mmsi']])), axis=1)
    
    # Find and remove duplicates where "own_mmsi" and "obst_mmsi" are swapped and "date_cpa" is within 2 minutes
    to_drop = set()
    seen_pairs = {}
    for idx, row in df.iterrows():
        pair = row['pair']
        date_cpa = row['date_cpa']
        
        if pair in seen_pairs:
            for prev_idx, prev_date in seen_pairs[pair]:
                if is_within_two_minutes(date_cpa, prev_date):
                    # Mark the current row for removal if conditions are met
                    to_drop.add(idx)
                    break
            else:
                # Add the current index and date if no duplicates were found in this pair
                seen_pairs[pair].append((idx, date_cpa))
        else:
            # Add the pair to the dictionary
            seen_pairs[pair] = [(idx, date_cpa)]
    
    # Drop the marked rows
    df = df.drop(to_drop)
    df = df.drop(columns='pair')  # Drop the temporary pair column
    return df

def save_file(df, output_path, filename, specific_month):
    if len(df) == 0:
        print(f'No {filename} cases found')
    else:
        output_path = output_path / f'{filename}.csv'
        if output_path.exists():
            output_path.unlink()
        df.to_csv(output_path, sep=';', encoding='utf-8', index=False)
        print(f'{filename} cases found: {len(df)}')

def save_file(df, output_path, filename, specific_month):
    if len(df) == 0:
        print(f'No {filename} cases found')
    else:
        if specific_month != None:
            output_path = output_path / f'{filename}_{specific_month}.csv'
        else:
            output_path = output_path / f'{filename}.csv'
            
        if output_path.exists():
            output_path.unlink()
        df.to_csv(output_path, sep=';', encoding='utf-8', index=False)
        print(f'{filename} cases found: {len(df)}')


def main(filename, specific_month):
    script_path = Path(__file__).resolve()
    grandparent_folder = (script_path.parent).parent

    analyzed_encounter_dir = grandparent_folder / "Data" / "Processing_files" / "Analyzed_encounters" / filename

    files = list(analyzed_encounter_dir.glob("*.csv"))

    if specific_month != None:
        specific_month_YYYY = specific_month[:4]
        specific_month_MM = specific_month[4:]
        files = [f for f in files if ((f.name.split(" ")[2][:2] == specific_month_MM) and (f.name.split(" ")[2][-5:-1] == specific_month_YYYY))]

    output_path = grandparent_folder / "Data" / "Output_data" / "Identified_encounters" / filename

    if not output_path.exists():
        output_path.mkdir(parents=True, exist_ok=True)
    
    HO_df, CRGW_df, CRSO_df, OTGW_df, OTSO_df = sort_cases(files)

    HO_df = remove_duplicates(HO_df)
    CRGW_df = remove_duplicates(CRGW_df)
    CRSO_df = remove_duplicates(CRSO_df)
    OTGW_df = remove_duplicates(OTGW_df)
    OTSO_df = remove_duplicates(OTSO_df)

    save_file(HO_df, output_path, "HO", specific_month)
    save_file(CRGW_df, output_path, "CRGW", specific_month)
    save_file(CRSO_df, output_path, "CRSO", specific_month)
    save_file(OTGW_df, output_path, "OTGW", specific_month)
    save_file(OTSO_df, output_path, "OTSO", specific_month)
