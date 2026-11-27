#!/bin/bash
#SBATCH --job-name=mf3d_drift
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Drift benchmark: oracle names + GT masks (run A) on the pose-drift views of the MF3D subset (eval/mf3d_drift.py).
#   NSHARDS=14 sbatch --array=0-13 --export=ALL,NSHARDS=14,COND=real,VOL=auto,POSES=arkit,TAG=base scripts/bouchet/mf3d_drift_A.sbatch
# Output: results/metafood3d/e2e/runs/drift_v1/raw/$TAG/$COND/$VOL/A/orbit/*.json. Code copy: $PROJ/pipeline_drift (never sync.sh).
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$PROJ/pipeline_drift/pipeline
R=$PROJ/results/metafood3d/e2e/runs/drift_v1
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE
python -u -m eval.mf3d_e2e_run $PROJ/data/metafood3d/e2e_scans_drift/${COND:?} $R/raw/${TAG:?}/$COND/${VOL:?} A --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --volume $VOL --variants orbit \
  --view-root $PROJ/data/metafood3d/e2e_scans_drift_views/$TAG/$COND/$VOL --poses ${POSES:-arkit} \
  --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} "$@"
