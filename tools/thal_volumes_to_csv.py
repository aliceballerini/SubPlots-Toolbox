#!/usr/bin/env python3

import csv
from pathlib import Path
import sys

if len(sys.argv) < 2:
    print ("Please provide a file path to the folder containing the volume lists.")
    sys.exit(1)

file_path = Path(sys.argv[1])

if not file_path.exists():
    print(f"The path '{file_path}' does not exist.")
    sys.exit(1)
if not file_path.is_dir():
    print(f"'{file_path}' is not a directory")
    sys.exit(1)

# Input files
in_file = file_path.joinpath("ThalamicNuclei.volumes.txt")

if in_file.exists():
    flag = "new"
else:
    lh_file = file_path.joinpath("thalamic-nuclei.lh.v13.T1.stats")
    rh_file = file_path.joinpath("thalamic-nuclei.rh.v13.T1.stats")
    flag = "old"

# Output file
out_file = Path("thalNucVolumes.csv")

# Mapping FreeSurfer names -> desired names
region_map = {
    "AV": "av",
    "VA": "va",
    "CeM": "cem",
    "VLa": "vla",
    "CM": "cm",
    "Pf": "pf",
    "MDl": "mdl",
    "CL": "cl",
    "LD": "ld",
    "LP": "lp",
    "VLp": "vlp",
    "VPL": "vpl",
    "MDm": "mdm",
    "PuA": "pulvinar",
    "PuI": "pulvinar",
    "PuM": "pulvinar",
    "PuL": "pulvinar",
}

# Desired output order
region_order = [
    "av",
    "va",
    "cem",
    "vla",
    "cm",
    "pf",
    "mdl",
    "cl",
    "ld",
    "lp",
    "vlp",
    "vpl",
    "mdm",
    "pulvinar",
]

if flag == "new":
    def read_fs_file(filename):
        values = {}
        with open(filename) as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) != 2:
                    continue
                region, value = parts
                values[region] = float(value)
            
        volsL = dict.fromkeys(region_order, 0)
        volsR = dict.fromkeys(region_order, 0)
        
        for region, value in values.items():
            if region.split("-")[1] in region_map:
                if region.split("-")[0] == "Left":
                    volsL[region_map[region.split("-")[1]]] += value
                elif region.split("-")[0] == "Right":
                    volsR[region_map[region.split("-")[1]]] += value
        
        return volsL, volsR
else:
    def read_fs_file(filename):
        values = {}
        with open(filename) as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) != 5:
                    continue
                region, value = parts[4], parts[3]
                values[region] = float(value)
            
        vols = dict.fromkeys(region_order, 0)
        
        for region, value in values.items():
            if region in region_map:
                vols[region_map[region]] += value
        
        return vols

if flag=="new":
    volsL, volsR = read_fs_file(in_file)
else:
    volsL = read_fs_file(lh_file)
    volsR = read_fs_file(rh_file)

with open(out_file, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["hemi", "region", "value"])

    for region, value in volsL.items():
        writer.writerow(["lh", region, value])

    for region, value in volsR.items():
        writer.writerow(["rh", region, value])

print(f"Saved {out_file}")
