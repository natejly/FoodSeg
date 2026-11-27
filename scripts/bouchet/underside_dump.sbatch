#!/bin/bash
#SBATCH --job-name=underside
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Underside study dump (CPU). Code copy: $PROJ/pipeline_underside (never sync.sh).
#   sbatch --array=0-13 --export=ALL,NSHARDS=14 scripts/bouchet/underside_dump.sbatch
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$PROJ/pipeline_underside/pipeline
R=$PROJ/results/metafood3d/e2e/runs/underside_v1/dump
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE
python -u -m eval.underside_dump mf3d $PROJ/data/metafood3d/e2e_scans $R/mf3d $PROJ/results/metafood3d/e2e/runs/drift_v1/split.json \
  --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}
