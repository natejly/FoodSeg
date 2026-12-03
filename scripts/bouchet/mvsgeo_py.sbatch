#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/mvsgeo/logs/%x-%j_%a.out
# Run `python -m $MOD $ARGS [--shard i --nshards n]` from the deployed tree (CPU).  env: CODE, MOD, ARGS, NSHARDS (array size; 0/unset = no sharding)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
SH=""; [ "${NSHARDS:-0}" -gt 1 ] && SH="--shard ${SLURM_ARRAY_TASK_ID:-0} --nshards $NSHARDS"
S0=$(date +%s)
python -u -m ${MOD:?} ${ARGS:?} $SH
echo "$(date -Is) mvsgeo_py $MOD job ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$? wall $(( $(date +%s) - S0 ))s" >> $P/mvsgeo/STATUS.md
