#!/bin/bash
#SBATCH --job-name=lift_eval
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Touching multi-item benchmark (GT masks -> lift -> volume) on pipeline_lift. CPU only.
#   NSHARDS=6 sbatch --array=0-5 --export=ALL,NSHARDS=6,TAG=before,VOL=plane scripts/bouchet/lift_eval.sbatch
# SCANS default $PROJ/data/metafood3d/touch_scans ; results -> $PROJ/results/metafood3d/e2e/runs/lift_v1/$TAG[_$VOL]
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=${CODE:-$PROJ/pipeline_lift/pipeline}
SCANS=${SCANS:-$PROJ/data/metafood3d/touch_scans}; RES=$PROJ/results/metafood3d/e2e/runs/lift_v1/${TAG:?}_${VOL:-plane}
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE
python -u -m eval.lift_touch_eval run $SCANS $RES --volume ${VOL:-plane} --view-root $PROJ/data/metafood3d/touch_views/${TAG}_${VOL:-plane} \
  --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} ${XARGS:-}
