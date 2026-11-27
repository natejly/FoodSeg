#!/bin/bash
#SBATCH --job-name=v5tfin
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthv5/logs/%x-%A_%a.out
# iphone_v2 tuning: re-finalize the stored raw renders (synthv5_tune_render.sbatch) under the variants in $VARIANTS, measure sensor / plane stats.
#   sbatch --array=0-N -export=ALL,VARIANTS=<json>,NAMES_0=a,b ... ; simpler: NAMES = comma list for this task (one array element per name via NAMELIST file)
#   sbatch --export=ALL,VARIANTS=<json>,OUT=<dir>,NAMELIST=<file with one name-group per line> --array=0-K scripts/bouchet/synthv5_tune.sbatch
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$P/resume_synthv5/code
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthv5
module load miniconda; source activate $P/envs/thesis
cd $CODE/pipeline
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$CODE:$CODE/pipeline
NAMES=$(sed -n "$((SLURM_ARRAY_TASK_ID + 1))p" ${NAMELIST:?})
python -u -m eval.lidar_tune_v2 ${OUT:?} --specs $S/test/specs --raw $S/tune/raw --variants ${VARIANTS:?} --names "$NAMES"
