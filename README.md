# Preprocessing of AIS-data to extract COLREG-relevant encounters
This preprocessing procedure extracts COLREG relevant situations from AIS data. The situations being extracted is identified head-on (HO), crossing (CR) and overtaking (OT)

## Workflow:
1. Put the AIS data in the data folder
	- If the data source is Kystverkets historical AIS data database:
		1. Create a new directory at [AIS_data_parquet-folder](/Data/AIS_data_parquet/) with filename of the test.
		2. Download AIS data from [Kystverkets historical AIS data database](https://hais.kystverket.no/), and put the files in the directory created at the previous step
	- If other AIS sources are used (has to be csv files)
		1. Create a new directory at [AIS_data](/Data/AIS_data/) with filename of the test.
		2. Put the csv files with AIS data in the directory created at the previous step
2. Configure the parameters of the test in the [parameter file](/params.yaml/)
3. Run the preprocessing procedure by running [main.py](/main.py/) (this step could take hours if the amount of data is big)
4. After the preprocessing procedure is finished the files containing the identified encounters could be found in the [Output_data folder](/Data/Output_data/)
### Configuration of preprocessing
To optimize the performance of the preprocessing, tuning should be considered. The most important steps to tune is the parameters in the initial filtering and run cases
where potential docking locations are found, and all AIS data within 1km from these docks is removed.

### Data flow

### Troubleshooting

 - If near generator is remarkably slow, check to see if all docks in the area is captured.


### Structure of the Data folder
**NB!** The original structure of the data-folder should not be altered, as the paths are being used in the scripts. The original file structure is:
```bash
├── Data
│   ├── AIS_data						
│   ├── AIS_data_parquet
│   ├── Output_data
│   ├── Processing_files
│   │   ├── AIS_data_docked_vessels_removed
│   │   ├── Analyzed_encounters
│   │   ├── Dock_locations
│   │   ├── Encounters
│   │   ├── Ship_info
```
  
  

###

  

###

### Sources: