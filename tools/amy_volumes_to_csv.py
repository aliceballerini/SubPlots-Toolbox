#!/usr/bin/env python3

import csv
from pathlib import Path
import sys

if len(sys.argv) < 2:
    print ("Error: Please provide a file path to the folder containing the volume lists.")
    sys.exit(1)

file_path = Path(sys.argv[1])

if not file_path.exists():
    print(f"Error: The path '{file_path}' does not exist.")
    sys.exit(1)
if not file_path.is_dir():
    print(f"Error: '{file_path}' is not a directory")
    sys.exit(1)
    
# Input files
lh_file = file_path.joinpath("lh.amygNucVolumes.txt")
rh_file = file_path.joinpath("rh.amygNucVolumes.txt")

if lh_file.exists():
    flag = "new"
else:
    lh_file = file_path.joinpath("amygdalar-nuclei.lh.T1.v22.stats")
    rh_file = file_path.joinpath("amygdalar-nuclei.rh.T1.v22.stats")
    flag = "old"

# Output file
out_file = Path("amygNucVolumes.csv")

# Mapping FreeSurfer names -> desired names
region_map = {
    "Lateral-nucleus": "lateral",
    "Basal-nucleus": "basal",
    "Accessory-Basal-nucleus": "accessory_basal",
    "Corticoamygdaloid-transitio": "corticoamygdaloid",
    "Anterior-amygdaloid-area-AAA": "anterior_amygdaloid",
    "Medial-nucleus": "medial",
    "Central-nucleus": "central",
    "Cortical-nucleus": "cortical",
    "Paralaminar-nucleus": "paralaminar",
}

# Desired output order
region_order = [
    "Lateral-nucleus",
    "Basal-nucleus",
    "Accessory-Basal-nucleus",
    "Corticoamygdaloid-transitio",
    "Anterior-amygdaloid-area-AAA",
    "Medial-nucleus",
    "Central-nucleus",
    "Cortical-nucleus",
    "Paralaminar-nucleus",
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
        return values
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
        return values    


lh = read_fs_file(lh_file)
rh = read_fs_file(rh_file)

with open(out_file, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["hemi", "region", "value"])

    for region in region_order:
        writer.writerow(["lh", region_map[region], lh[region]])

    for region in region_order:
        writer.writerow(["rh", region_map[region], rh[region]])

print(f"Saved {out_file}")
