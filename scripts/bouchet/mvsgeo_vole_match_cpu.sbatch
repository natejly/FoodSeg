#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=32
#SBATCH --mem=64G
#SBATCH --time=1-00:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/mvsgeo/logs/%x-%j_%a.out
# Foodkit VolE stage gpu on the CPU (GPU=0): features + exhaustive matching, one scene per array task.  env: SCENES (space separated), CODE
set -uo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
export DATA=$S/realval/foodkit/extracted/FoodKit_dataset W=$S/mvsgeo/foodkit SIF=$S/mvsgeo/containers STAGE=gpu GPU=0
arr=(${SCENES:?}); s=${arr[${SLURM_ARRAY_TASK_ID:-0}]}
SCENE=$s bash ${CODE:?}/scripts/bouchet/mvsgeo_vole.sh
echo "$(date -Is) mvsgeo_vole_match_cpu $s job ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$?" >> $P/mvsgeo/STATUS.md
