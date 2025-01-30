import geopandas as gpd
import pyproj
import matplotlib.pyplot as plt
from shapely.geometry import Point
from shapely.ops import transform
import pandas as pd
from pathlib import Path
from shapely.geometry import box

def main(dock_filename):
    root_path = ((Path(__file__).resolve().parent).parent).parent
    map_folder = root_path /  "Plotting_tools" / "Data"

    docks_path = root_path / "Data" / "Processing_files" / "Dock_locations" / f"{dock_filename}_docks.csv"

    dock_locations = pd.read_csv(docks_path, sep=';')

    ### Preliminary processing:
    # Load the .prj file and create a CRS object
    prj_file_path = map_folder / "fjordkatalogen_omrade.prj"

    with open(prj_file_path, 'r') as prj_file:
        prj_txt = prj_file.read()

    # Create a CRS object from the .prj text
    crs = pyproj.CRS.from_wkt(prj_txt)

    # Load the shapefile with the CRS from the .prj file
    shapefile_path = map_folder / "fjordkatalogen_omrade.shp"
    sea_borders = gpd.read_file(shapefile_path)
    sea_borders.crs = crs

    # Ensure the GeoDataFrame is in WGS84 (EPSG:4326) for consistency
    sea_borders = sea_borders.to_crs(epsg=4326)
    #slice_gdf = sea_borders


    ######################################################
    # Get the bounding box of the dock locations
    min_lon, min_lat = dock_locations['lon'].min()-0.1, dock_locations['lat'].min()-0.05
    max_lon, max_lat = dock_locations['lon'].max()+0.1, dock_locations['lat'].max()+0.05

    # Create the bounding box polygon using shapely's box function
    bounding_box = gpd.GeoDataFrame(
        geometry=[box(min_lon, min_lat, max_lon, max_lat)],
        crs='EPSG:4326'  # Ensure the CRS is WGS84
    )

    # Filter sea borders that intersect with the bounding box
    relevant_sea_borders = sea_borders[sea_borders.intersects(bounding_box.iloc[0].geometry)]

    # Dissolve the relevant sea borders
    relevant_sea_borders['dissolve_field'] = 1
    slice_gdf = relevant_sea_borders.dissolve(by='dissolve_field')

    # Dissolve the polygons based on the common value
    slice_gdf = slice_gdf.dissolve(by='dissolve_field')


    utm_crs = 'EPSG:32632'  # UTM zone 32N
    slice_gdf_utm = slice_gdf.to_crs(utm_crs)


    slice_gdf_utm = slice_gdf.to_crs(utm_crs)




    # PyProj transformer: WGS84 <-> UTM (automatic zone determination for each point)
    utm_proj = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)
    wgs84_proj = pyproj.Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True)

    boundaries = slice_gdf_utm.boundary.unary_union

    fig, ax = plt.subplots(figsize=(15, 15))

    # Transform the geometries to WGS84 (longitude and latitude)
    slice_gdf_wgs84 = slice_gdf_utm.to_crs(epsg=4326)
    # point_gs_wgs84 = point_gs_utm.to_crs(epsg=4326)

    # Plot the dissolved polygons (fjord boundaries)
    slice_gdf_wgs84.plot(ax=ax, color='lightblue', edgecolor='black', alpha=0.5)
    # Plot the center point
    # point_gs_wgs84.plot(ax=ax, color='red', marker='o', markersize=50, label='Vessel')
    # ax.scatter(df['lon'].values, df['lat'].values, s=10, label='Initial clusters')
    ax.scatter(dock_locations['lon'], dock_locations['lat'], c='r', marker='x', label = 'Dock locations')
    ax.set_xlim(slice_gdf_wgs84.total_bounds[[0, 2]])
    ax.set_ylim(slice_gdf_wgs84.total_bounds[[1, 3]])

    # Add circles
    added_labels = set()  # Track added labels
    for _, row in dock_locations.iterrows():
        # Get the WGS84 point
        lon, lat = row["lon"], row["lat"]
        point = Point(lon, lat)
        
        # Transform to UTM
        point_utm = transform(utm_proj.transform, point)
        
        # Create a buffer of 1000 meters (1 km) in UTM
        buffer_utm = point_utm.buffer(1000)
        
        # Transform the buffered geometry back to WGS84
        buffer_wgs84 = transform(wgs84_proj.transform, buffer_utm)
        
        # Plot the buffered circle
        x, y = buffer_wgs84.exterior.xy
        label = '1 km buffer' if '1 km buffer' not in added_labels else None
        ax.fill(x, y, color="red", alpha=0.3, label=label)
        added_labels.add('1 km buffer')  # Mark the label as added

    ax.set_xlim(dock_locations['lon'].min()-0.05, dock_locations['lon'].max()+0.05)
    ax.set_ylim(dock_locations['lat'].min()-0.02, dock_locations['lat'].max()+0.02)

    plt.legend()
    plt.title('Dock locations')
    plt.xlabel('Longitude [deg]')
    plt.ylabel('Latitude [deg]')
    # fig.savefig('new_fjord_boundaries_with_dock_locations.pdf')
    plt.show()

