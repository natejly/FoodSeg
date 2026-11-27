#!/bin/bash
#SBATCH --job-name=mf3d_adrender
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Noise-condition re-render of the 125 non-bowl watertight MF3D objects (eval/mf3d_noise_render.py): s1..s4, ipad, arc90/150/210.
#   NSHARDS=20 sbatch --array=0-19 --export=ALL,NSHARDS=20 scripts/bouchet/mf3d_adaptive_render.sbatch
# Runs from the SEPARATE code copy $PROJ/geom_repo/pipeline (scp'd files only), never the shared $PROJ/pipeline.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
module load miniconda
source activate $PROJ/envs/thesis
cd $PROJ/geom_repo/pipeline
export OMP_NUM_THREADS=4 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$PROJ/geom_repo/pipeline
KEYS=$PROJ/data/metafood3d/adaptive_keys.txt
[ -s $KEYS ] || python3 - <<PY
import json, glob
ks = [json.load(open(f)) for f in sorted(glob.glob("$PROJ/data/metafood3d/e2e_scans/orbit/*/gt.json"))]
open("$KEYS", "w").write("\n".join(g["key"] for g in ks if not g["bowl"] and g["watertight"]) + "\n")
PY
python -u -m eval.mf3d_noise_render $PROJ/data/metafood3d/3D_Mesh.tar.gz $PROJ/data/metafood3d/complete_dataset_nutrition_v2.xlsx \
  $KEYS $PROJ/data/metafood3d/adaptive_scans --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}
