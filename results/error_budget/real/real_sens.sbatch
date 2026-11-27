#!/bin/bash
#SBATCH --job-name=eb_real_sens
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=02:00:00
#SBATCH --array=0-7
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_diag/real/sens-%A_%a.out
# Real-scan sensitivity harness (pipeline/eval/errbudget_real_run.py; copy in real/), 2 scans x 4 variant shards.
# Masks = results/real_meals/<scan>/masks rsynced to real/masks.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
module load miniconda
source activate $PROJ/envs/thesis
SCANS=(20261017_212836_scan 20261017_213105_scan)
S=${SCANS[$((SLURM_ARRAY_TASK_ID / 4))]}; SH=$((SLURM_ARRAY_TASK_ID % 4))
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 EB_PIPE=$PROJ/resume_diag/pipeline EB_WORK=$PROJ/resume_diag/real/work_$SLURM_ARRAY_TASK_ID EB_SCANS=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/real_alt/scans EB_MASKS=$PROJ/resume_diag/real/masks
mkdir -p $PROJ/resume_diag/real/runs
cd $PROJ/resume_diag
python -u real/errbudget_real_run.py $S real/runs/${S}_sh$SH.json --shard $SH/4
