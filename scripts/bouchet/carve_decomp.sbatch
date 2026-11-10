#!/bin/bash
#SBATCH --job-name=carvedec
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Carve-residual decomposition (CPU). Code copy $PROJ/pipeline_carve2 (never sync.sh).
#   sbatch --array=0-13 --export=ALL,NSHARDS=14 scripts/bouchet/carve_decomp.sbatch
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$PROJ/pipeline_carve2/pipeline
R=$PROJ/results/metafood3d/e2e/runs/carve_residual_v1
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$CODE
python -u -m eval.carve_decomp $PROJ/data/metafood3d/3D_Mesh.tar.gz $PROJ/data/metafood3d/complete_dataset_nutrition_v2.xlsx \
  $PROJ/data/metafood3d/e2e_scans $PROJ/results/metafood3d/e2e/runs/drift_v1/split.json $R/decomp --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}
