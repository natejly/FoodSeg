#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=12
#SBATCH --mem=48G
#SBATCH --time=1-00:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/mvsgeo/logs/%x-%j_%a.out
# Foodkit VolE stages sfm + mvs (CPU).  Array task i handles the i-th scene of SCENES (space separated).  env: SCENES, CODE
set -uo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
export DATA=$S/realval/foodkit/extracted/FoodKit_dataset W=$S/mvsgeo/foodkit SIF=$S/mvsgeo/containers
arr=(${SCENES:?}); s=${arr[${SLURM_ARRAY_TASK_ID:-0}]}
export SCENE=$s OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-12}
STAGE=sfm bash ${CODE:?}/scripts/bouchet/mvsgeo_vole.sh && STAGE=mvs bash $CODE/scripts/bouchet/mvsgeo_vole.sh
echo "$(date -Is) mvsgeo_vole_cpu $s job ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$?" >> $P/mvsgeo/STATUS.md
