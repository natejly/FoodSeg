#!/bin/bash
#SBATCH --job-name=lift_render
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=6
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Render touching multi-item MF3D scans (eval/mf3d_touch_scan.py) into $PROJ/data/metafood3d/touch_scans (CPU).
#   NSHARDS=8 sbatch --array=0-7 --export=ALL,NSHARDS=8 scripts/bouchet/lift_render.sbatch [--n-scenes 60 --pose-noise-mm 0]
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$PROJ/pipeline_lift/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=4 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$CODE
OUT=${OUT:-$PROJ/data/metafood3d/touch_scans}
python -u -m eval.mf3d_touch_scan $PROJ/data/metafood3d/3D_Mesh.tar.gz $PROJ/data/metafood3d/complete_dataset_nutrition_v2.xlsx \
  --out $OUT --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} "$@"
