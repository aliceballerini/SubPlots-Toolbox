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
lh_file = file_path.joinpath("lh.hippoSfVolumes.txt")
rh_file = file_path.joinpath("rh.hippoSfVolumes.txt")

if lh_file.exists():
    flag = "new"
else:
    lh_file = file_path.joinpath("hipposubfields.lh.T1.v22.stats")
    rh_file = file_path.joinpath("hipposubfields.rh.T1.v22.stats")
    flag = "old"

# Output file
out_file = Path("hippNucVolumes.csv")

# Mapping FreeSurfer names -> desired names
region_map = {
    "CA1-head": "ca1",
    "CA1-body": "ca1",
    "CA3-head": "ca2ca3",
    "CA3-body": "ca2ca3",
    "CA4-head": "ca4",
    "CA4-body": "ca4",
    "GC-ML-DG-head": "dg",
    "GC-ML-DG-body": "dg",
    "molecular_layer_HP-head": "ml",
    "molecular_layer_HP-body": "ml",
    "hippocampal-fissure": "fissure",
    "presubiculum-head": "subiculum",
    "presubiculum-body": "subiculum",
    "parasubiculum": "subiculum",
    "subiculum-head": "subiculum",
    "subiculum-body": "subiculum",
    "fimbria": "fimbria",
    "Hippocampal_tail": "tail",
}

# Desired output order
region_order = [
    "ca1",
    "ca2ca3",
    "ca4",
    "dg",
    "ml",
    "fissure",
    "subiculum",
    "fimbria",
    "tail",
]

if flag=="new":
    def read_fs_file(filename):
        values = {}
        with open(filename) as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) != 2:
                    continue
                region, value = parts
                values[region] = float(value)
            
        vols = dict.fromkeys(region_order, 0)
        
        for region, value in values.items():
            if region in region_map:
                vols[region_map[region]] += value
        
        return vols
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

lh = read_fs_file(lh_file)
rh = read_fs_file(rh_file)

with open(out_file, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["hemi", "region", "value"])

    for region, value in lh.items():
        writer.writerow(["lh", region, value])

    for region, value in rh.items():
        writer.writerow(["rh", region, value])
        
print(f"Saved {out_file}")
