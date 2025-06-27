import scripts.parquet_to_csv as parquet_to_csv
import scripts.initial_filtering as initial_filtering
import scripts.formatting_and_resampling as formatting_and_resampling
import scripts.near_data as near_data
import scripts.get_situations as get_situations
import scripts.interpolate_cases_60s as interpolate_cases_60s 
import scripts.generate_ship_data as generate_ship_data
import scripts.situation_analysis as situation_analysis
import scripts.post_processing as post_processing
import scripts.extract_timeseries as extract_timeseries

from time import time
import yaml

def specific_month_formatting(month):
    """Function to check if the specific month is in the correct format. If not, the process will run for all months"""
    if ((len(month) == 6) and (month.isdigit())):
        return month
    else:
        print("WARNING! The specific month is not in the correct format. The process will run for all months. Correct format is YYYYMM")
        return None

if __name__ == '__main__':
    print("Starting the Collision Avoidance Identifier")
    start_time = time()

    print("Reading parameters")
    with open("params.yaml", 'r') as stream:
        try:
            params = yaml.safe_load(stream)
        except yaml.YAMLError as exc:
            print(exc)
    try:
        dcpa_hourly_batch = bool(params["dcpa_hourly_batch"])
    except KeyError:
        print("DCPA hourly batch parameter error in params.yaml. Defaulting to False.")
        dcpa_hourly_batch = False

    filename = str(params["filename"])
    if(params["specific_month"] != None):
        specific_month = specific_month_formatting(str(params["specific_month"]))
    else:
        specific_month = None

    
    if(params["run_conditions"]["parquet_to_csv"]):
        start_parquet_to_csv = time()
        print("Conversion of parquet to csv")
        if(parquet_to_csv.main(filename, specific_month)):
            end_parquet_to_csv = time()
        else:
            print("Error. No Parquet files found. Exiting process")
            exit()
        print(f'Parquet to CSV completed in {end_parquet_to_csv - start_parquet_to_csv:.2f} seconds')
    
    if(params["run_conditions"]["initial_filtering"]):
        start_initial_filtering = time()
        print("Initial Filtering of data")
        initial_filtering.main(filename, params['initial_filtering'], specific_month)
        end_initial_filtering = time()
        print(f'Initial Filtering completed in {end_initial_filtering - start_initial_filtering:.2f} seconds')
    
    if(params["run_conditions"]["formatting_and_resampling"]):
        start_formatting_and_resampling = time()
        print("Formatting and Resampling of data")
        formatting_and_resampling.main(filename, specific_month)
        end_formatting_and_resampling = time()
        print(f'Formatting and Resampling completed in {end_formatting_and_resampling - start_formatting_and_resampling:.2f} seconds')

    if(params["run_conditions"]["near_data"]):
        start_near_data = time()
        print("Near Generator")
        near_data.main(filename, params["near_data"], specific_month, dcpa_hourly_batch)
        end_near_data = time()
        print(f'Near Generator completed in {end_near_data - start_near_data:.2f} seconds')
    
    if(params["run_conditions"]["get_situations"]):
        start_get_situations = time()
        print("Get Situations")
        get_situations.main(filename, specific_month, dcpa_hourly_batch)
        end_get_situations = time()
        print(f'Get Situations completed in {end_get_situations - start_get_situations:.2f} seconds')

    if(params["run_conditions"]["interpolate_cases"]):
        start_interpolate_cases_60s = time()
        print("Interpolating Cases")
        interpolate_cases_60s.main(filename, specific_month)
        end_interpolate_cases_60s = time()
        print(f'Interpolating Cases completed in {end_interpolate_cases_60s - start_interpolate_cases_60s:.2f} seconds')

    if(params["run_conditions"]["generate_ship_data"]):
        start_generate_ship_data = time()
        print("Generating Ship Data")
        generate_ship_data.main(filename)
        end_generate_ship_data = time()
        print(f'Generating Ship Data completed in {end_generate_ship_data - start_generate_ship_data:.2f} seconds')
    
    if(params["run_conditions"]["situation_analysis"]):
        start_run_cases = time()
        print("Analyzing situations")
        situation_analysis.main(filename, params["situation_analysis"], specific_month)
        end_run_cases = time()
        print(f'Analyzing situations completed in {end_run_cases - start_run_cases:.2f} seconds')

    if(params["run_conditions"]["post_processing"]):
        start_post_processing = time()
        print("Post Processing")
        post_processing.main(filename, specific_month)
        end_post_processing = time()
        print(f'Post Processing completed in {end_post_processing - start_post_processing:.2f} seconds')
    
    if(params["run_conditions"]["extract_timeseries"]):
        start_extract_timeseries = time()
        print("Extracting Time Series")
        extract_timeseries.main(filename, params["extract_timeseries"], specific_month)
        end_extract_timeseries = time()
        print(f'Extract timeseries completed in {end_extract_timeseries - start_extract_timeseries:.2f} seconds')

    end_time = time()
    print(f'Process completed in {end_time - start_time:.2f} seconds')