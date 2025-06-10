# Preprocessing of AIS-data to extract COLREG-relevant encounters
This preprocessing procedure extracts COLREG relevant situations from AIS data. The situations being extracted is identified head-on (HO), crossing (CR) and overtaking (OT) situations. The algorithms used to identify encounters is mainly developed by Olav Vassbotn, which is documented in his master thesis [*Analysis of ship collision risk encounters and COLREG behaviours using machine learning and AIS data*](https://ntnuopen.ntnu.no/ntnu-xmlui/handle/11250/2996836), and Inger B. Hagen, which is documented in the report [*Safety and COLREG evaluation for marine collision avoidance algorithms*](https://www.sciencedirect.com/science/article/pii/S0029801823023752).
The formulae defining the different encounter situations were pruposed by Kyle Woerner et al. in the report [*Quantifying protocol evaluation for autonomous collision avoidance*](https://link.springer.com/article/10.1007/s10514-018-9765-y).


### Data flow

![Dataflow in preprocessing procedure](/images/Git_README_fig.svg)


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

### Configuration and tuning of preprocessing
When running the preprocessing procedure you can either run it for 1 year of data, or for a specific month. This is chosen in the [parameter file](/params.yaml/) with the parameter *specific_month*. If only certain days are of interest this could be done by only including the parquet files associated with those days in the [AIS data parquet directory](/Data/AIS_data_parquet/)

To optimize the performance of the preprocessing, tuning should be considered. The most important steps to tune is the parameters in *initial filtering* and *situation analysis*:

For the initial filtering proper tuning of the DBScan parameters is crucial to get an accurate localization of docking sites (there are a lot of resources about tuning DBScan, such as [this site](https://www.restack.io/p/hyperparameter-tuning-answer-dbscan-cat-ai)). Small amounts of data could result in bad localization of docks, therefore it is advised to use a large amount of AIS data at this step (~ 1 year). Position of docks could also be set/modified manually by creating/modifying a csv file in the same format as the [example file](/Data/Processing_files/Dock_locations/MossHorten2022_example_docks.csv).


For Situation analysis the thresholds of HO, CR and OT, found in the [parameter file](/params.yaml/), should be set to catch appropriate encounters in the area. These parameters is described in the report [*Safety and COLREG evaluation for marine collision avoidance algorithms*](https://www.sciencedirect.com/science/article/pii/S0029801823023752) by Inger B. Hagen et al.

## Dependencies
The dependencies can be found in [requirements.txt](/requirements.txt). These can be installed by cloning the repository and running `pip install .`
 at [collision_avoidance_identifier root](/).

## Plotting tools
Some [plotting tools](/Plotting_tools/) is also provided, but only work for AIS data in norwegian waters, as geo-data is used to plot the shoreline. 
The plotting tools can be used to: 
 - Plot docks: Plots the identified docks and the are where AIS data is being removed from the analysis.
 - Plot case: Plots an animation of a case identified in *get situations*. The case files can be found at the [encounter directory](/Data/Processing_files/Encounters/).
 - Plot encounter set: Plots encounters identified as HO, CRGW, CRSO, OTGW or OTSO from *situation analysis*. The set of cases can be found at the [identified encounters directory]()
#### Workflow of plotting tools:
1. Configure the parameters in the [plotting parameter file](/Plotting_tools/plotting_params.yaml/)
2. Run [main_plotting.py](/Plotting_tools/main_plotting.py/)


## Troubleshooting
 - If a step fails, or there is suspicion that a step in the preprocessing procedure has failed it is recommended to delete the files generated 
 - If near generator is remarkably slow, check to see if all docks in the area is captured. This can be checked by manual inspection using the plotting tool for docks. 
	- An typical error is that the user forgets to alter the filename_dock_locations parameter, which could result in no stationary vessels being removed from the processed data.

## Tips for Running  

- When downloading AIS data from the [Kystverkets Historical AIS Data Database](https://hais.kystverket.no/), it is recommended to use Microsoft Edge as the browser. This recommendation comes from the service provider due to known issues with downloads when using Firefox or Chrome. Users have reported encountering these issues, including personal experiences of such difficulties.  

- Before executing the full preprocessing procedure, it is advisable to first run only the *parquet_to_csv* and *initial_filtering* steps. These steps can be configured in the [parameters file](/params.yaml). After this initial run, use the [plotting tool](/Plotting_tools/main_plotting.py), *plot_docks*, to verify that the identified docking sites are logically positioned. In this context, a docking site could be a harbor, fish farm, ferry terminal, or similar location.  

- If the identified docking sites appear incorrect or misplaced, delete the generated docking files located in [/Data/Processing_files/Dock_locations/]. This includes both the *filename*_docks.csv and *filename*_initial.csv files. Once the docking site identification is satisfactory, the complete preprocessing procedure can then be executed.  


## Structure of the Data folder
**NB!** The original structure of the data-folder should not be altered, as the paths are being used in the scripts. The original file structure is:
```bash
├── Data
│   ├── AIS_data						
│   ├── AIS_data_parquet
│   ├── Output_data
│   │   ├── Encounter_timeseries
│   │   ├── Identified_encounters
│   ├── Processing_files
│   │   ├── AIS_data_docked_vessels_removed
│   │   ├── Analyzed_encounters
│   │   ├── Dock_locations
│   │   ├── Encounters
│   │   ├── Ship_info
```

## Citation

If referencing this work, please cite:

> **Staurnes, Tor H. (2025).** *Data-Driven Prediction of Maritime Vessel Behavior in Collision Avoidance Scenarios Using AIS Data and Deep Learning*. Master thesis, NTNU.
  
BibTeX citation:
```
@Article{MasterThesisStaurnes,
   author = {Staurnes, Tor H.},
   school = {NTNU, Norwegian University of Science and Technology},
   title = {Data-Driven Prediction of Maritime Vessel Behavior in Collision Avoidance Scenarios Using AIS Data and Deep Learning},
   address = {Trondheim, Norway},
   year = {2025},
   month = {June},
   note= {NTNU, Master thesis}
   }
```
