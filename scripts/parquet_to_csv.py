import pyarrow.parquet as pq
import pandas as pd
from pathlib import Path

def parquet_to_dataframe(parquet_file_path, batch_size=1000000):
    """
    Converts a .snappy.parquet file to a pandas DataFrame.

    Parameters:
        parquet_file_path (str): The path to the input Parquet file.
        batch_size (int): Number of rows per batch to read.

    Returns:
        pandas.DataFrame: A DataFrame containing the data from the Parquet file.
    """
    # Open the Parquet file using PyArrow
    try:
        parquet_file = pq.ParquetFile(parquet_file_path)
    except Exception as e:
        print(f'Error opening Parquet file: {e}')
        return None

    # Initialize an empty list to store each batch's DataFrame
    data_frames = []

    # Iterate over the Parquet file in batches
    for batch in parquet_file.iter_batches(batch_size=batch_size):
        # Convert the batch to a pandas DataFrame
        df = batch.to_pandas()

        # Rename columns
        df = df.rename(columns={'speed_over_ground': 'sog', 'longitude': 'lon', 'latitude': 'lat', "course_over_ground": "cog", "status":"nav_status"})
        


        if 'geometry' in df.columns:
            df = df.drop(columns=['geometry'])
        if 'hex_7' in df.columns:
            df = df.drop(columns=['hex_7'])
        if 'hex_14' in df.columns:
            df = df.drop(columns=['hex_14'])
        if 'y' in df.columns:
            df = df.drop(columns=['y'])
        if 'x' in df.columns:
            df = df.drop(columns=['x'])

        # Append to the list
        data_frames.append(df)
    

    # Concatenate all DataFrames into a single DataFrame
    full_df = pd.concat(data_frames, ignore_index=True)
    
    return full_df

def split_df_by_date(df):
    df['date_time_utc'] = pd.to_datetime(df['date_time_utc'])
    grouped = df.groupby(df['date_time_utc'].dt.date)
    datasets_by_date = {str(date): group for date, group in grouped}
    return datasets_by_date


def main(filename, specific_month):
    # Specify the path to your .snappy.parquet file
    files_converted_or_exists = False
    script_path = Path(__file__).resolve()
    grandparent_folder = (script_path.parent).parent

    

    if specific_month != None:
        AIS_data_parent = grandparent_folder / "Data" / "AIS_data" / filename / specific_month
    else:
        AIS_data_parent = grandparent_folder / "Data" / "AIS_data" / filename

    if not (AIS_data_parent.exists() and any(AIS_data_parent.iterdir())):
        directory = grandparent_folder / "Data" / "AIS_data_parquet" / filename
        files = list(directory.rglob('*.snappy.parquet'))

        dataFrames = dict()
        
        for file in files:
            csv_filename = Path(file).stem.split("_")[1].replace("-", "")[:6] # Extract the dates from the snappy.parquet file

            if(specific_month != None) and (csv_filename != specific_month):
                continue
            df = parquet_to_dataframe(file)
            if csv_filename not in dataFrames:
                dataFrames[csv_filename] = df
            else:
                dataFrames[csv_filename] = pd.concat([dataFrames[csv_filename], df])
                dataFrames[csv_filename] = dataFrames[csv_filename].reset_index(drop = True)
                dataFrames[csv_filename] = dataFrames[csv_filename].sort_values(by = "date_time_utc")
            files_converted_or_exists = True

        AIS_dir = grandparent_folder / "Data" / "AIS_data" / filename
        AIS_dir.mkdir(parents=True, exist_ok=True)

        for key in dataFrames:
            daily_datasets = split_df_by_date(dataFrames[key])
            AIS_data_child = AIS_dir / key
            AIS_data_child.mkdir(parents=True, exist_ok=True)
            
            for date, daily_df in daily_datasets.items():

                daily_filename = f'{date}.csv'
                daily_df.to_csv(AIS_data_child / daily_filename, index=False, sep=";")
    else:
        files_converted_or_exists = True
        print(f'CSV-data already exists for {filename}. Skipping conversion from parquet to csv.')
    return files_converted_or_exists