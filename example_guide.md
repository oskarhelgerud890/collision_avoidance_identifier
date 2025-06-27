## Example Guide: Running CAI with Sample Data

Processed AIS data from three days of vessel traffic in the Moss–Horten area is available in the [data folder](/Data/). The corresponding output is located in the [output folder](/Data/Output_data/). To get started with CAI, we recommend replicating this example.

The sample dataset is named: **MossHorten2022_example**

### Workflow

1. **Duplicate the Example Data**  
   Copy the directory [AIS_data_parquet/MossHorten2022_example](/Data/AIS_data_parquet/MossHorten2022_example/) and paste it in the same location with a new name (e.g., `MossHorten2022_example_2`).  
   You should now have a directory at `/Data/AIS_data_parquet/your_filename/` containing 3 `.parquet` files.

2. **Update Parameters**  
   Open the [parameter file](/params.yaml/) and change the `filename` parameter to match your new directory name.  
   This effectively treats the dataset as completely unseen, simulating the process of running CAI on any new input data.

3. **Run Preprocessing**  
   Execute [main.py](/main.py/) to start preprocessing. This typically takes around 5 minutes, depending on your hardware.  
   **Note:** The only step *not* executed in this configuration is dock identification, as three days of AIS data is insufficient for robust dock detection. The provided **MossHorten2022_example** dock-file is therefore used.

4. **Review Output**  
   Once preprocessing is complete, results will be available in the [Output_data folder](/Data/Output_data/). The output should closely match that of **MossHorten2022_example**, with the only difference being the randomly generated case names.
