#!/bin/bash
# v7 held-out driver. gen: submit 12 tasks x 10 scenes (8000-8119, SEED=7, SPLIT=novel). NO run_meal / SAM, nothing opened (results/v7/V7_PREREG.md).
#   gen | readiness (sanity + leakage, see seg_v7_prep.sh; run on the login node, CPU only)
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
case "${1:-}" in
gen) mkdir -p $P/v7/logs; sbatch --parsable --partition=gpu_rtx6000 --gpus=1 --array=0-11 --export=ALL,SPLIT=novel,START=8000,N=10,SEED=7 $(dirname $0)/synthv7_gen.sbatch;;
readiness) bash $(dirname $0)/seg_v7_prep.sh $P/v7/code;;
esac
