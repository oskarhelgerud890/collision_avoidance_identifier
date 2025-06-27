from scripts.utility_scripts.AutoVerification import AutoVerification
from dataclasses import asdict
import os
import time
import pandas as pd
import numpy as np
import multiprocessing as mp
from itertools import chain
from pathlib import Path

""" Extracts parameters from the cases
Can also be used to plot cases/situations
Plotting requires basemap (used with conda and python 3.8.10)   """

multiple = True

plot_trajectories = False
plot_case = False

SPECIFIC_OWN_NAME = ''  # Set to '' for no specific and automatic plotting

SPECIFIC_OBST_NAMES = ['']  # Set to '' for no specific and automatic plotting

unique_case = ''  # Set to '' for non unique case-code (plot all).
# To plot specific case add case-code of the file

TRAJ = None  # Set to None if automatic trajectory detection

cpu_usage = 80
overwrite = False


# ---------------------------------------------------------------------------------------------------
# Combined algorithm
def get_case_param_from_file(case_name, root, filename, run_params):
    if not multiple and unique_case != '' and unique_case not in case_name:
        return

    from os import path

    if not multiple:
        print(path.join(root, case_name))
    
    script_path = Path(__file__).resolve()
    grandparent_folder = (script_path.parent).parent
    ship_path = str(grandparent_folder / "Data" / "Processing_files" / "Ship_info" / f'{filename}_ship_data.csv')

    output_path = grandparent_folder / "Data" / "Processing_files" / "Analyzed_encounters" / filename

    if not output_path.exists():
        output_path.mkdir(parents=True, exist_ok=True)

    # ship_path = '.\\' + root.split('\\')[1] + '\\''full_shipdata.csv'
    AV = AutoVerification(ais_path=path.join(root, case_name),
                          ship_path=ship_path,
                          r_colregs_2_max= run_params['r_colregs_2_max'],
                          r_colregs_3_max= 3000,
                          r_colregs_4_max= 400,
                          epsilon_course= run_params['epsilon_course'],
                          epsilon_speed= run_params['epsilon_speed'],
                          alpha_critical_13= run_params['alpha_critical_13'],
                          alpha_critical_14= run_params['alpha_critical_14'],
                          alpha_critical_15= run_params['alpha_critical_15'],
                          phi_OT_min= run_params['phi_OT_min'],
                          phi_OT_max= run_params['phi_OT_max'])

    AV.find_ranges()  # Find ranges between all ships

    for vessel in AV.vessels:

        AV.find_maneuver_detect_index(vessel)  # Find maneuvers made by ownship
        for obst in AV.vessels:
            if vessel.id == obst.id:
                continue
            sits = []
            sit_happened = False
            for k in range(AV.n_msgs):
                if AV.entry_criteria(vessel, obst, k) != AV.NAR:  # Find applicable COLREG rules between all ships
                    sit_happened = True
                if k == 0:
                    continue
                if AV.situation_matrix[vessel.id, obst.id, k] != AV.situation_matrix[vessel.id, obst.id, k - 1]:
                    sits.append(k)
            if sit_happened:
                AV.filter_out_non_complete_situations(vessel, obst)
    start = ' - '
    end = '-60-sec'
    code = case_name[case_name.find(start) + len(start):case_name.rfind(end)]
    code = code[-5:]

    params = []
    for vessel in AV.vessels:
        if vessel.travel_dist < run_params["min_travel_distance"] or 7 in vessel.nav_status: # Remember to adjust this
            continue
        plot = False

        # Get vessel name
        if SPECIFIC_OWN_NAME == '':
            specific_own_name = vessel.name
        else:
            specific_own_name = SPECIFIC_OWN_NAME
        specific_obst_names = SPECIFIC_OBST_NAMES

        for obst in AV.vessels:
            if vessel.id != obst.id and not all(x == 0 for x in AV.situation_matrix[vessel.id, obst.id, :]):
                arr = AV.situation_matrix[vessel.id, obst.id, :]
                arr[0] = AV.NAR
                end_pt_indices = np.where(np.logical_and(arr[:-1] != arr[1:],
                                                         np.logical_or(arr[:-1] == 0, arr[1:] == 0)))[0]

                if len(end_pt_indices) > 0:
                    plot = True

                for start, stop in zip(end_pt_indices[0::2], end_pt_indices[1::2]):
                    if stop - start < run_params["min_sit_duration"]:
                        continue
                    sit_params = AV.constructParams(vessel, obst, start + 1, stop + 1)

                    if sit_params is None:
                        continue

                    param_dict = asdict(sit_params)

                    if False and not multiple:
                        print(param_dict)  # debug disabled

                    if SPECIFIC_OBST_NAMES == ['']:
                        specific_obst_names = [obst.name]

                    param_dict['case'] = code
                    param_dict['dataset'] = Path(root).parent.parent.stem
                    params.append(param_dict)

                    if plot and plot_trajectories and not multiple:
                        if specific_obst_names == ['']:
                            specific_obst_names = [obst.name]

                        if vessel.name == specific_own_name:
                            AV.OWN_SHIP = vessel.id
                            if TRAJ is None:
                                traj = param_dict['maneuver_index_own']
                            else:
                                traj = TRAJ
                            AV.plot_trajectories(show_trajectory_at=traj,
                                                 specific_obst_names=specific_obst_names)

    if plot_case:
        AV.plot_case()

    data_bank = pd.DataFrame(params)
    start = ' - '
    end = '-60-sec'
    code = case_name[case_name.find(start) + len(start):case_name.rfind(end)]
    data_bank.to_csv(output_path / f'Params - {code}.csv', sep=';', index=False)
    del data_bank


#################################################################################
def main(filename, run_params, specific_month):

    script_path = Path(__file__).resolve()
    grandparent_folder = (script_path.parent).parent
    encounter_dir = grandparent_folder / "Data" / "Processing_files" / "Encounters" / filename

    paths = [str(d) for d in encounter_dir.iterdir() if d.is_dir()]

    if specific_month != None:
        paths = [d for d in paths if specific_month in d]

    encounter_count = 0

    total_encounters = sum(len([f for f in files if f.endswith("60-sec.csv")]) for path in paths for _, _, files in os.walk(path))

    for root, dirs, files in chain.from_iterable(os.walk(path) for path in paths):
        proc = []
        import random
        import sys
        import psutil

        random.shuffle(dirs)
        random.shuffle(files)

        for case_name in files:
            # if case_name.endswith("60-sec.csv") and ("BWO1P" in case_name): # TODO remove last condition
            if case_name.endswith("60-sec.csv"):
                if not multiple:
                    get_case_param_from_file(case_name, root, filename, run_params)
                    continue
                p = mp.Process(target=get_case_param_from_file, args=(case_name, root, filename, run_params))
                proc.append(p)
                p.start()

                encounter_count += 1

                sys.stdout.flush()
                sys.stdout.write(
                    "Working encounter %s/%s - children working %s        \r" % (encounter_count, total_encounters, len(proc)))

                while psutil.cpu_percent() > cpu_usage:
                    for ps in proc:
                        ps.join(timeout=0)
                        if not ps.is_alive():
                            proc.remove(ps)
                    time.sleep(0.5)

        while len(mp.active_children()) > 0:
            time.sleep(0.5)
