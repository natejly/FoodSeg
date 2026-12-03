#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=20G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/posefix/logs/%x-%j_%a.out
# CPU pose-refinement study (eval.posefix_poseerr: refit | cf | analyze).  env: CODE (deployed tree + COMMIT), ARGS (CLI args string after the module name).
# Array: shard = array task id of array size (appended as --shard/--nshards for refit and cf only).  Export the vars and use --export=ALL.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ARGS=${ARGS:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
SH=""
if [ -n "${SLURM_ARRAY_TASK_ID:-}" ] && [ "${SHARDED:-1}" = 1 ]; then SH="--shard $SLURM_ARRAY_TASK_ID --nshards ${SLURM_ARRAY_TASK_COUNT:-1}"; fi
S0=$(date +%s)
eval "python -u -m eval.posefix_poseerr $ARGS $SH"
echo "$(date -Is) posefix job ${SLURM_JOB_NAME:-} ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$? wall $(( $(date +%s) - S0 ))s" >> $P/posefix/STATUS.md
