#!/bin/bash
#SBATCH --job-name=mf3d_lres
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# CPU re-score of the labelling fix from the masks already on the scans (eval/mf3d_labels_resim.py). OUT = labels_v1_resim raw dir.
#   NSHARDS=20 sbatch --array=0-19 --export=ALL,NSHARDS=20,OUT=<.../runs/labels_v1_resim/raw> scripts/bouchet/mf3d_labels_resim.sbatch [--pairs F] [--no-merge]
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$PROJ/pipeline_mf3d_labels
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE
R=$PROJ/results/metafood3d/e2e/runs
python -u -m eval.mf3d_labels_resim $PROJ/data/metafood3d/e2e_scans $R/robust_v1/raw ${OUT:?} $PROJ/data/metafood3d/e2e_scans_labels_resim --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} "$@"
