#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=16
#SBATCH --mem=48G
#SBATCH --time=12:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/mvsgeo/logs/%x-%j_%a.out
# Foodkit VolE v2 (sequential matching, ~250 frames, masked undistortion, own scale fit), one scene per array task.  env: SCENES (space separated), CODE, FRAMES (default 250)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=${CODE:?}/pipeline OMP_NUM_THREADS=16
arr=(${SCENES:?}); s=${arr[${SLURM_ARRAY_TASK_ID:-0}]}
cd $CODE/pipeline
python -u -m eval.mvsgeo_vole2 --scene $s --data $S/realval/foodkit/extracted/FoodKit_dataset --work $S/mvsgeo/foodkit2 --frames ${FRAMES:-250}
echo "$(date -Is) mvsgeo_vole2 $s job ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-}" >> $P/mvsgeo/STATUS.md
