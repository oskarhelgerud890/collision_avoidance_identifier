# Preprocessing of AIS-data to extract COLREG-relevant encounters
This preprocessing procedure extracts COLREG relevant situations from AIS data. The situations being extracted is identified head-on (HO), crossing (CR) and overtaking (OT) situations. The algorithms used to identify encounters is mainly developed by Olav Vassbotn, which is documented in his master thesis [*Analysis of ship collision risk encounters and COLREG behaviours using machine learning and AIS data*](https://ntnuopen.ntnu.no/ntnu-xmlui/handle/11250/2996836), and Inger B. Hagen, which is documented in the report [*Safety and COLREG evaluation for marine collision avoidance algorithms*](https://www.sciencedirect.com/science/article/pii/S0029801823023752).
The formulae defining the different encounter situations were pruposed by Kyle Woerner et al. in the report [*Quantifying protocol evaluation for autonomous collision avoidance*](https://link.springer.com/article/10.1007/s10514-018-9765-y).


### Data flow

![Dataflow in preprocessing procedure](/images/Git_README_fig.svg)


## Getting Started with CAI

This package includes example data. Instructions for running the example can be found in the [example guide](/example_guide.md).  
**Note:** Make sure to install all dependencies before running the example.

## Workflow:
1. **Add AIS Data to the Appropriate Folder**  
   Each folder should contain data for **only one year**. If processing multiple years, use separate folders for each.
   - **Using Kystverket's Historical AIS Data**  
     1. Create a new directory in [AIS_data_parquet](/Data/AIS_data_parquet/) named after your test.  
     2. Download data from [Kystverkets historical AIS data database](https://hais.kystverket.no/) and place the files in the directory you created.
   - **Using Other AIS Sources (CSV format only)**  
     1. Create a new directory in [AIS_data](/Data/AIS_data/) named after your test.  
     2. Place the CSV files in the directory you created in the correct format (mirror the filename and directory structure of the [example files](/Data/AIS_data/MossHorten2022_example)).
2. Configure the parameters of the test in the [parameter file](/params.yaml/)
3. Run the preprocessing procedure by running [main.py](/main.py/) (this step could take hours if the amount of data is big)
4. After the preprocessing procedure is finished the files containing the identified encounters could be found in the [Output_data folder](/Data/Output_data/)

### Tips for Dataset Generation

To ensure correct setup and optimal performance when generating datasets:
1. **Verify Dock Identification**  
   Before running the full pipeline, execute only the *parquet-to-CSV* conversion and *initial filtering* steps (configured in the [parameter file](/params.yaml/)).  
   Use the dock plotting tool to confirm that a reasonable number of docks are identified, and validate them with satellite imagery (e.g., [Google Maps](https://www.google.com/maps)).  
   Inaccurate dock detection can greatly increase runtime, as stationary vessels will be incorrectly included in DCPA calculations (*near data* step).  
   If you're generating multiple datasets for the same area, dock identification only needs to be done once and can be reused.
2. **Test with a Single Month**  
   To reduce processing time, run the pipeline for a single month (configured in the [parameter file](/params.yaml/)).  
   Review the results to evaluate performance before processing a full year of data.
3. **Inspect Encounter Validity**  
   Use the *plot encounter set* in [plotting tools](/Plotting_tools/) to visualize and assess identified encounters.  
   If many encounters appear to be misclassified, adjust parameters as needed. Repeat steps 2 and 3 until the results are satisfactory.
4. **Generate Full Dataset**  
   Once validated, proceed with generating the complete datasets.


### Configuration and Tuning of Preprocessing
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
