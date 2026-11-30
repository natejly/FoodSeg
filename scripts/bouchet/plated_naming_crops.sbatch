#!/bin/bash
#SBATCH --job-name=pl_crop
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# CPU stage of the plated naming run (PLATED_NAMING_PREREG): fuse + plane + crops per dev scene. No GPU.
#   sbatch --array=0-7 --export=ALL,NSHARDS=8,CODEDIR=$PROJ/pipeline_namesig_3105f866,LIST=$PROJ/results/user_hints/plated_naming/dev_list.txt scripts/bouchet/plated_naming_crops.sbatch
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$CODEDIR/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE
python -u -m eval.user_hints.plated_naming crops $LIST $PROJ/results/user_hints/plated_naming --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}
