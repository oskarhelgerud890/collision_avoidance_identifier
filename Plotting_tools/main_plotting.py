import Scripts.animate_set_cases as animate_set_cases
import Scripts.animate_60s_case as animate_60s_case
import Scripts.plot_docks as plot_docks

import yaml

def specific_month_formatting(month):
    """Function to check if the specific month is in the correct format. If not, the process will run for all months"""
    if ((len(month) == 6) and (month.isdigit())):
        return month
    else:
        print("WARNING! The specific month is not in the correct format. The process will run for all months. Correct format is YYYYMM")
        return None

def case_formatting(case):
    if case is not None and len(case) == 5 and str(case).isupper():
        return True
    return False

def encounter_type_formatting(encounter_type):
    valid_encounter_types = {"HO", "CRGW", "CRSO", "OTSO", "OTGW"}
    return encounter_type in valid_encounter_types

if __name__ == "__main__":
    import os
    print("Current working directory:", os.getcwd())
    with open("Plotting_tools/plotting_params.yaml", 'r') as stream:
        try:
            params = yaml.safe_load(stream)
        except yaml.YAMLError as exc:
            print(exc)

    if(params["specific_month"] != None):
        specific_month = specific_month_formatting(str(params["specific_month"]))
    else:
        specific_month = None

    if(params["run_conditions"]["plot_encounter_set"]):
        print("Plotting encounter set")
        if(encounter_type_formatting(params["plot_encounter_set"]["encounter_type"])):
            animate_set_cases.main(params["filename"], params["plot_encounter_set"]["encounter_type"], params["plot_encounter_set"]["fullscreen"], specific_month)
        else:
            print("Encounter type parameter not formatted correctly. Valid types are: HO, CRGW, CRSO, OTSO, OTGW")
    
    if(params["run_conditions"]["plot_case"]):
        print("Plotting case")
        if((case_formatting(params["plot_case"]["case_name"]))):
            case_name = str(params["plot_case"]["case_name"])
            animate_60s_case.main(params["filename"], case_name, fullscreen = params["plot_case"]["fullscreen"])
        else:
            print("Case parameter not formatted correctly")

    if(params["run_conditions"]["plot_docks"]):
        print("Plotting docks")
        plot_docks.main(params["filename_dock_locations"])