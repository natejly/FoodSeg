#!/bin/bash
#SBATCH --job-name=mf3d_adsweep
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Adaptive-margin sweep on the noise-condition scans; NSHARDS=20 sbatch --array=0-19 --export=ALL,NSHARDS=20 scripts/bouchet/mf3d_adaptive_sweep.sbatch
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
module load miniconda
source activate $PROJ/envs/thesis
cd $PROJ/geom_repo/pipeline
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$PROJ/geom_repo/pipeline
python -u -m eval.mf3d_adaptive_sweep $PROJ/data/metafood3d/adaptive_scans $PROJ/results/metafood3d/e2e/runs/geom_adaptive/sweep \
  --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}
