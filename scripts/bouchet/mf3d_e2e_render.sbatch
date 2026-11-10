#!/bin/bash
#SBATCH --job-name=mf3d_render
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
#
# Render MetaFood3D meshes as fake ARKit scans (eval/mf3d_to_scan.py), one shard per array task.
#   sbatch --array=0-9 scripts/bouchet/mf3d_e2e_render.sbatch [extra mf3d_to_scan args, e.g. --limit 5]
# Output: $PROJ/data/metafood3d/e2e_scans/{orbit,top1}/<cat>__<inst>/   (NSHARDS = array size, set with --export=ALL,NSHARDS=10)
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
module load miniconda
source activate $PROJ/envs/thesis
cd $PROJ/pipeline
export OMP_NUM_THREADS=4 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$PROJ/pipeline
OUT=${OUT:-$PROJ/data/metafood3d/e2e_scans}
python -u -m eval.mf3d_to_scan $PROJ/data/metafood3d/3D_Mesh.tar.gz $PROJ/data/metafood3d/complete_dataset_nutrition_v2.xlsx \
  --out $OUT --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} "$@"
