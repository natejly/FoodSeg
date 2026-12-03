#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --job-name=lowring_repro
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/lowring/logs/%x-%j.out
# Low-ring study: reproduction gate of the shared stock frames of an arm (T1 / T2 / T3) against the stock DEV scans, all 40 scenes (eval.lowring_qa --repro).  env: CODE, ARMS, ARMROOT, OUT
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ARMS=${ARMS:?}; ARMROOT=${ARMROOT:-$S/lowring/arms}; OUT=${OUT:-$S/lowring/repro}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline; mkdir -p $OUT
for ARM in $ARMS; do python -m eval.lowring_qa --repro $ARMROOT/$ARM $S/lowring/lists/all.txt --json $OUT/$ARM.json; done
