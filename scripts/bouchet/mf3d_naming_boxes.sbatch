#!/bin/bash
#SBATCH --job-name=nm_boxes
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Food boxes (3D footprint projected into the 3 naming frames) for every MF3D scan: NSHARDS=16 sbatch --array=0-15 --export=ALL,NSHARDS=16 ...
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$PROJ/pipeline_naming/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE
python -u -m eval.mf3d_naming_exp boxes $PROJ/data/metafood3d/e2e_scans ${RES:-$PROJ/results/metafood3d/e2e/runs/naming_v2/exp} --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}
