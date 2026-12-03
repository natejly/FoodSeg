#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000,gpu_h100
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/mvsgeo/logs/%x-%j.out
# Foodkit VolE stage gpu (features + matching) over a scene list, sequentially (one GPU job at a time).  env: SCENES (space separated), CODE (dir holding scripts/bouchet/mvsgeo_vole.sh)
set -uo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
export DATA=$S/realval/foodkit/extracted/FoodKit_dataset W=$S/mvsgeo/foodkit SIF=$S/mvsgeo/containers STAGE=gpu
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
for s in ${SCENES:?}; do SCENE=$s bash ${CODE:?}/scripts/bouchet/mvsgeo_vole.sh; done
echo "$(date -Is) mvsgeo_vole_gpu job ${SLURM_JOB_ID:-} done scenes: $SCENES" >> $P/mvsgeo/STATUS.md
