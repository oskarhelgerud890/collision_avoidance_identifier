import pandas as pd
from pathlib import Path

def main(filename):
    
    script_path = Path(__file__).resolve()
    grandparent_folder = (script_path.parent).parent

    ship_info_path = grandparent_folder / "Data" / "Processing_files" / "Ship_info" / f"{filename}_ship_data.csv"

    if not ship_info_path.exists():
        print(f"Generating ship info file for {filename}")
        encounter_files_dir = grandparent_folder / "Data" / "Processing_files" / "Encounters" / filename

        files = [file for file in encounter_files_dir.rglob('*.csv') if '60-sec' not in file.name and '_info' not in file.name]

        
        def read_and_filter(file):
            return pd.read_csv(file, usecols=['date_time_utc','mmsi','imo','ship_name','callsign','length','draught','ship_type'], chunksize=10000, sep=";")  # Use chunk processing

        combined_iter = (
            chunk for file in files for chunk in read_and_filter(file)
        )
        
        combined_df = pd.concat(combined_iter, ignore_index=True)
        combined_df['date_time_utc'] = pd.to_datetime(combined_df['date_time_utc'])
        sorted_df = combined_df.sort_values(by='date_time_utc')

        mmsis = sorted_df['mmsi'].unique()

        ship_info_rows = []
        potential_error = []


        for mmsi in mmsis:
            ship = sorted_df[sorted_df['mmsi'] == mmsi]
            date_min = ship['date_time_utc'].min()
            date_max = ship['date_time_utc'].max()
            imo = ship['imo'].iloc[0]
            name = ship['ship_name'].iloc[0]
            callsign = ship['callsign'].iloc[0]
            length = ship['length'].iloc[0]
            draught = ship['draught'].iloc[0]
            ship_type = ship['ship_type'].iloc[0]
            

            ship_info_rows.append({
                'mmsi': mmsi,
                'imo': imo,
                'name': name,
                'callsign': callsign,
                'length': length,
                'draught': draught,
                'type': ship_type,
                'date_min': date_min,
                'date_max': date_max
            })

            del ship
        ship_info_df = pd.DataFrame(ship_info_rows)
        ship_info_df.to_csv(ship_info_path, index=False, sep=';')
    else:
        print(f"Ship info file already exists for {filename}")
