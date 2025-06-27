import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import matplotlib.animation as animation
from matplotlib.lines import Line2D
import os
import pyproj
import geopandas as gpd
from matplotlib.widgets import Button  # Import Button
from pathlib import Path
from shapely.geometry import box

import warnings
warnings.filterwarnings("ignore", category=pd.errors.SettingWithCopyWarning)

def main(filename, case_ID, ownship_mmsi=None, obst_mmsi=None, start_idx = None, stop_idx = None, fullscreen=True):
    root_path = ((Path(__file__).resolve().parent).parent).parent
    map_folder = root_path /  "Plotting_tools" / "Data"

    enc_path = root_path / "Data" / "Processing_files" / "Encounters" / filename

    def find_case_files(case_id, search_path):
        case_files = []
        for root, dirs, files in os.walk(search_path):
            for file in files:
                if case_id in file:
                    case_files.append(os.path.join(root, file))
        return case_files

    case_files = find_case_files(case_ID, enc_path)

    sixty_sec_files = [file for file in case_files if "60-sec" in file]

    if len(sixty_sec_files) == 0:
        print("No case found. Aborting")
        return

    case_file = sixty_sec_files[0]

    df = pd.read_csv(case_file, sep=";")
    df["date_time_utc"] = pd.to_datetime(df["date_time_utc"])
    timestamps = df["date_time_utc"].unique()
    timestamps_series = pd.to_datetime(timestamps)

    mmsi_dfs = dict()
    ids = []
    for i, mmsi in enumerate(df["mmsi"].unique()):
        mmsi_dfs[mmsi] = df.loc[df["mmsi"] == mmsi]
        ids.append(mmsi)
        if start_idx != None or stop_idx != None:
            mmsi_dfs[mmsi] = mmsi_dfs[mmsi].iloc[start_idx:stop_idx+1]
            # mmsi_dfs[mmsi].reset_index(drop=True, inplace=True)

    plotting_dfs = []

    for j, mmsi in enumerate(mmsi_dfs):
        lon = []
        lat = []
        for i, timestamp in enumerate(timestamps_series):
            if timestamp in mmsi_dfs[mmsi]["date_time_utc"].values:
                if(mmsi_dfs[mmsi].loc[mmsi_dfs[mmsi]["date_time_utc"] == timestamp]["sog"].values[0] == 0.0):
                    lon.append(0.0)
                    lat.append(0.0)
                else:
                    lon.append(mmsi_dfs[mmsi].loc[mmsi_dfs[mmsi]["date_time_utc"] == timestamp]["lon"].values[0])
                    lat.append(mmsi_dfs[mmsi].loc[mmsi_dfs[mmsi]["date_time_utc"] == timestamp]["lat"].values[0])
            else:
                lon.append(None)
                lat.append(None)
        plotting_dfs.append(pd.DataFrame({"date_time_utc": timestamps_series, "lon": lon, "lat": lat}))

    # Initialize the figure and artists
    fig, ax = plt.subplots()
    # Add this line to make the plot window fullscreen
    if fullscreen:
        figManager = plt.get_current_fig_manager()
        figManager.full_screen_toggle()
    plt.subplots_adjust(bottom=0.2)  # Adjust layout to fit the button below
    scatter_points = []
    line_handles = []

    for i in range(len(ids)):
        if (ownship_mmsi != None) and (obst_mmsi != None):
            if ids[i] == ownship_mmsi:
                scat = ax.scatter([], [], label="Ownship", color="blue")
                line_handle, = ax.plot([], [], lw=1, color="blue")
            elif ids[i] == obst_mmsi:
                scat = ax.scatter([], [], label="Obstacle", color="red")
                line_handle, = ax.plot([], [], lw=1, color="red")
            else:
                scat = ax.scatter([], [], label=f'Vessel {ids[i]}', alpha=0.4)
                line_handle, = ax.plot([], [], lw=1, alpha=0.4)
        else:
            scat = ax.scatter([], [], label=f'Vessel {ids[i]}')
            line_handle, = ax.plot([], [], lw=1)
        scatter_points.append(scat)
        line_handles.append(line_handle)

    ax.legend()
    ax.set_xlim(df["lon"].min() - 0.04, df["lon"].max() + 0.04)
    ax.set_ylim(df["lat"].min() - 0.01, df["lat"].max() + 0.01)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title(f'Case: {case_ID} Vessel Positions Over Time')

    prj_file_path =  map_folder / "fjordkatalogen_omrade.prj"
    with open(prj_file_path, 'r') as prj_file:
        prj_txt = prj_file.read()

    crs = pyproj.CRS.from_wkt(prj_txt)
    shapefile_path = map_folder / "fjordkatalogen_omrade.shp"
    sea_borders = gpd.read_file(shapefile_path)
    sea_borders.crs = crs
    sea_borders = sea_borders.to_crs(epsg=4326)

    # Filter out invalid longitude values
    df = df[df["lon"] < 180]

    min_lon = df["lon"].min()
    max_lon = df[df["lon"] < 180]["lon"].max()
    min_lat = df["lat"].min()
    max_lat = df[df["lat"] < 180]["lat"].max()


    # # Get the bounding box of the dock locations
    # min_lon, min_lat = df['lon'].min()-0.1, df['lat'].min()-0.05
    # max_lon, max_lat = df[df["lon"] < 180]["lon"].max()+0.1, df[df["lat"] < 180]["lat"].max()+0.05

    # Create the bounding box polygon using shapely's box function
    bounding_box = gpd.GeoDataFrame(
        geometry=[box(min_lon-0.05, min_lat-0.05, max_lon+0.1, max_lat+0.1)],
        crs='EPSG:4326'  # Ensure the CRS is WGS84
    )

    # Filter sea borders that intersect with the bounding box
    relevant_sea_borders = sea_borders[sea_borders.intersects(bounding_box.iloc[0].geometry)]

    # Dissolve the relevant sea borders
    relevant_sea_borders['dissolve_field'] = 1
    slice_gdf = relevant_sea_borders.dissolve(by='dissolve_field')

    utm_crs = 'EPSG:32632'
    slice_gdf_utm = slice_gdf.to_crs(utm_crs)
    slice_gdf_wgs84 = slice_gdf_utm.to_crs(epsg=4326)
    slice_gdf_wgs84.plot(ax=ax, color='lightblue', edgecolor='black', alpha=0.5)

    def update(frame):
        if frame == start_idx or frame == 0:
            for scat in scatter_points:
                scat.set_offsets([[np.nan, np.nan]])
            for line in line_handles:
                line.set_data([], [])
        ax.set_title(f'Case: {case_ID} Vessel Positions - Time Elapsed: 0 min 0 sec', loc="center")
        sim_time = (timestamps_series[frame] - min(timestamps_series)).total_seconds()
        sim_minutes = int(sim_time // 60) % 60
        sim_seconds = int(sim_time % 60)
        ax.set_title(f'Case: {case_ID} Vessel Positions - Time Elapsed: {sim_minutes} min {sim_seconds} sec", loc="center')

        ax.set_xlim([min_lon - 0.05, max_lon + 0.05])
        ax.set_ylim([min_lat - 0.02, max_lat + 0.02])

        for i, plotting_df in enumerate(plotting_dfs):
            lon = plotting_df.iloc[frame]["lon"]
            lat = plotting_df.iloc[frame]["lat"]
            if lon == 0 or lat == 0:
                scatter_points[i].set_offsets([[np.nan, np.nan]])
                continue
            if pd.notna(lon) and pd.notna(lat):
                scatter_points[i].set_offsets([[lon, lat]])
            else:
                scatter_points[i].set_offsets([[np.nan, np.nan]])
            valid_points = (plotting_df["lon"] > min_lon) & (plotting_df["lat"] > min_lat) & (plotting_df["lon"] < max_lon) & (plotting_df["lat"] < max_lat)
            line_lon = plotting_df["lon"][:frame+1][valid_points[:frame+1]].values
            line_lat = plotting_df["lat"][:frame+1][valid_points[:frame+1]].values
            line_handles[i].set_data(line_lon, line_lat)

        return scatter_points + line_handles

    ani = animation.FuncAnimation(
        fig=fig,
        func=update,
        frames=len(timestamps_series) if (start_idx == None or stop_idx == None) else range(start_idx, stop_idx+1),
        interval=200,
        blit=False,
    )

    def close(event):
        plt.close(fig)

    ax_button = plt.axes([0.45, 0.05, 0.1, 0.075])
    button = Button(ax_button, 'Close')
    button.on_clicked(close)

    plt.show()