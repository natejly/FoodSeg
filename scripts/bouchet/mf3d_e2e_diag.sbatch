#!/bin/bash
#SBATCH --job-name=mf3d_diag
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Geometry diagnostics on watertight MF3D objects (eval/mf3d_e2e_diag.py): NSHARDS=6 sbatch --array=0-5 --export=ALL,NSHARDS=6 ...
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
module load miniconda; source activate $PROJ/envs/thesis
cd $PROJ/pipeline
export OMP_NUM_THREADS=4 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$PROJ/pipeline
python -u -m eval.mf3d_e2e_diag $PROJ/data/metafood3d/3D_Mesh.tar.gz $PROJ/data/metafood3d/complete_dataset_nutrition_v2.xlsx \
  $PROJ/data/metafood3d/e2e_scans $PROJ/results/metafood3d/e2e/diag --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}
