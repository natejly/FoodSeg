#!/bin/bash
#SBATCH --job-name=cvana
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --array=0-5
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_carve/logs/%x-%A_%a.out
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$PROJ/resume_carve
module load miniconda; source activate $PROJ/envs/thesis
cd $R/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$R:$R/pipeline
python -u -m eval.carvefix_analytic $R/out/analytic --shard ${SLURM_ARRAY_TASK_ID} --nshards 6
