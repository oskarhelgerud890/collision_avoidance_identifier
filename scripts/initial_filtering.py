import pandas as pd
import pandas as pd
from sklearn.cluster import DBSCAN
import pyproj
from pathlib import Path
from scipy.spatial import cKDTree
import sys

def localization_docks(filename, dock_name ,db_parameters, specific_month):
    sys.stdout.flush()
    sys.stdout.write("Starting localization of docks... Reading AIS data...\r")
    script_path = Path(__file__).resolve()
    grandparent_folder = (script_path.parent).parent
    if specific_month != None:
        outer_directory = grandparent_folder / "Data" / "AIS_data" / filename / specific_month
    else:
        outer_directory = grandparent_folder / "Data" / "AIS_data" / filename

    files = list(outer_directory.rglob('*.csv'))
    
    def read_and_filter(file):
        return pd.read_csv(file, sep=";", usecols=['lon','lat','sog', 'date_time_utc'], chunksize=10000)  # Use chunk processing

    combined_iter = (
        chunk[chunk['sog'] < 0.5] for file in files for chunk in read_and_filter(file)
    )
    
    combined_df = pd.concat(combined_iter, ignore_index=True)
    combined_df['date_time_utc'] = pd.to_datetime(combined_df['date_time_utc'])
    sorted_df = combined_df.sort_values(by='date_time_utc')
    
    chunk_size = 150000
    chunks_initial = [sorted_df[i:i + chunk_size] for i in range(0, sorted_df.shape[0], chunk_size)]
    
    del combined_df  # Free up memory 
    del sorted_df  # Free up memory 
    
    initial_clusters_total = []
    for i,chunk in enumerate(chunks_initial):
        sys.stdout.flush()
        sys.stdout.write("Running initial DBScan-clustering on data chunks: %s/%s        \r" % (i+1, len(chunks_initial)))
        initial_clusters_total.append(db_scan_clustering(chunk, db_parameters["initial"]))
    print("Initial clustering completed.")

    
    initial_clusters_df = pd.concat(initial_clusters_total, ignore_index=True)
    initial_clusters_df.to_csv(grandparent_folder / "Data" / "Processing_files" / "Dock_locations" / f"{dock_name}_initial.csv", index=False,sep=";")

    chunks_docks = [initial_clusters_df[i:i + chunk_size] for i in range(0, initial_clusters_df.shape[0], chunk_size)]
    docks_total = []
    for i,chunk in enumerate(chunks_docks):
        sys.stdout.flush()
        sys.stdout.write("Running docks DBScan-clustering on initial chunks: %s/%s        \r" % (i+1, len(chunks_docks)))
        docks_total.append(db_scan_clustering(chunk, db_parameters["docks"]))
    docks_total_df = pd.concat(docks_total, ignore_index=True)
    docks_total_df.to_csv(grandparent_folder / "Data" / "Processing_files" / "Dock_locations" / f"{dock_name}_docks.csv", index=False,sep=";")
    
def generate_ship_info(df, filename, grandparent_folder):
    ship_info_df = df[["mmsi","imo","name","callsign","length","width","type","date_min","date_max"]]
    mmsi = df['mmsi'].unique()
    for m in mmsi:
        df_mmsi = df.loc[df["mmsi"] == m]
        ship_info_df.loc[ship_info_df["mmsi"] == m, "date_min"] = min(df_mmsi["date_time_utc"])
        ship_info_df.loc[ship_info_df["mmsi"] == m, "date_max"] = max(df_mmsi["date_time_utc"])


    ship_info_df.to_csv(grandparent_folder / "Data" / "Processing_files" / "Ship_info" / f"{filename}_ship_info.csv", index=False, sep=";")


def db_scan_clustering(chunk, db_parameters):
    # Step 3: Convert latitude and longitude to meters for DBScan
    # Using a UTM projection to convert lat/lon to a planar coordinate system
    proj = pyproj.Proj(proj='utm', zone=32, ellps='WGS84', preserve_units=False)

    # Apply the projection to lat/lon
    chunk['x'], chunk['y'] = proj(chunk['lon'].values, chunk['lat'].values)

    # Step 4: DBScan clustering
    # Set DBScan parameters: eps (distance in meters), and min_samples (number of points to form a cluster)
    eps = db_parameters["eps"]  # distance in meters for DBScan clustering
    min_pts = db_parameters["min_pts"]  # minimum number of points for a valid cluster

    # Perform DBScan
    dbscan = DBSCAN(eps=eps, min_samples=min_pts)
    chunk['cluster'] = dbscan.fit_predict(chunk[['x', 'y']])

    # Step 5: Filter out noise points (DBScan assigns -1 to noise)
    df_clusters = chunk[chunk['cluster'] != -1]

    # Step 6: Calculate center of each cluster to identify dock locations
    clusters = df_clusters.groupby('cluster').agg({
        'lat': 'mean',
        'lon': 'mean',
        'x': 'mean',
        'y': 'mean',
    }).reset_index()

    # Rename columns for readability
    clusters.columns = ['cluster', 'lat', 'lon', 'x', 'y']

    # Display or save the results
    return clusters

def remove_docks(filename, docks_df, distance_docks, specific_month):
    print("Removing dock data from ship data...")
    script_path = Path(__file__).resolve()
    grandparent_folder = (script_path.parent).parent
    docks_removed_directory_parent = grandparent_folder / "Data" / "Processing_files" / "AIS_data_docked_vessels_removed" / filename
    
    if specific_month != None:
        AIS_data_directory = grandparent_folder / "Data" / "AIS_data" / filename / specific_month
    else:
        AIS_data_directory = grandparent_folder / "Data" / "AIS_data" / filename

    files = list(AIS_data_directory.rglob('*.csv'))

    utm_zone = 32
    proj = pyproj.Proj(proj='utm', zone=utm_zone, ellps='WGS84', preserve_units=False)

    for file in files:
        ais_df = pd.read_csv(file,sep=";")
        ais_df['date_time_utc'] = pd.to_datetime(ais_df['date_time_utc'])
        ais_df['x'], ais_df['y'] = proj(ais_df['lon'].values, ais_df['lat'].values)
        
        ## Remove docks
        dock_tree = cKDTree(docks_df[['x', 'y']].values)
        distances, _ = dock_tree.query(ais_df[['x', 'y']].values, distance_upper_bound=distance_docks)
        ais_df_filtered = ais_df[distances > distance_docks]

        directory_name = str(file).split("\\")[-2]

        docks_removed_directory_child = docks_removed_directory_parent / directory_name
        docks_removed_directory_child.mkdir(parents=True, exist_ok=True)
        ais_df_filtered.to_csv(docks_removed_directory_child / str(file).split("\\")[-1], index=False, sep=";")

        

def main(filename, params, specific_month):
    script_path = Path(__file__).resolve()
    grandparent_folder = (script_path.parent).parent
    outer_directory = grandparent_folder / "Data" / "Processing_files"

    if(specific_month != None):
        ais_data_docked_removed = outer_directory / "AIS_data_docked_vessels_removed" / filename / specific_month
    else:
        ais_data_docked_removed = outer_directory / "AIS_data_docked_vessels_removed" / filename

    if not (ais_data_docked_removed.exists()  and any(ais_data_docked_removed.iterdir())):
        dock_data_path = outer_directory / "Dock_locations" / f"{params["filename_dock_locations"]}_docks.csv"
        if not (dock_data_path.exists()):
            print("Dock data not found. Starting processing...")
            localization_docks(filename, params["filename_dock_locations"], params["db_parameters"], specific_month)
        else:
            print("Dock data already exists. Skipping processing.")

        docks_df = pd.read_csv(dock_data_path, sep=";")
        remove_docks(filename, docks_df, params["distance_docks"], specific_month)
    else:
        print("Docked vessels already removed. Skipping initial filtering.")

    