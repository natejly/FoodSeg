#!/bin/bash
# SINGLE ENTRY POINT of FROZEN-1: one scan directory (simulated or real) -> per food item: name, volume (mL), mass (g), kcal.
#   bash scripts/bouchet/frz_scan.sh CODE SCAN_DIR OUT_ROOT [ARMS]        (ARMS default FROZEN1,BASE; submits ONE GPU job that runs every stage; result files are written under OUT_ROOT)
#   when the job is done:  python -m eval.frozen_run show --root OUT_ROOT --arm FROZEN1        (on any node with the thesis env; or: cat OUT_ROOT/runs/FROZEN1/real/<scan>.json)
# The scan directory is only read (a blind work copy of symlinks is made per stage).  Simulated scans need no GT; real scans: frames as the scan has them, shipped frame handling.
set -euo pipefail
CODE=${1:?CODE}; SCAN=${2:?SCAN_DIR}; ROOT=${3:?OUT_ROOT}; ARMS=${4:-FROZEN1,BASE}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
mkdir -p "$ROOT/lists" "$S/frozen/logs"
printf 'real\t%s\n' "$(readlink -f "$SCAN")" > "$ROOT/lists/R.txt"
export CODE ROOT MODE=real CAPS=R ARMS
sbatch --parsable --export=ALL --time=06:00:00 --job-name=frz_scan "$CODE/scripts/bouchet/frz_gpu.sbatch"
