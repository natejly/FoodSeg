#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --nice=800
#SBATCH --job-name=nm2_py
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/namer2/logs/%x-%A_%a.out
# MAIN/namer2: one python module on the CPU (the collector `eval.valdev_kcal`, the scorer of the track, ...).  Never a GPU, never an LLM server (OPENAI_BASE_URL is unset: a name without a table row is
# priced from the cached fallback of $ROOT/kcal_cache.json or the flagged generic median).  Modelled on vfz_py.sbatch.
#   env: CODE (the code dir the module is imported from)  ROOT (kcal cache root: $ROOT/kcal_cache.json, or KCAL_CACHE=<file>)  PYMOD  PYARGS  [TAG (status line label)]
#        [SHARD=1: append --shard $SLURM_ARRAY_TASK_ID --nshards $NSH]
#   export CODE=$S/namer2/code_<sha8> ROOT=... PYMOD=eval.valdev_kcal PYARGS="collect ..." TAG=collect; sbatch --export=ALL $CODE/scripts/bouchet/nm2_py.sbatch
# One status line per task is appended to $S/namer2/STATUS.log.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; N=$S/namer2
: "${CODE:?}"; : "${ROOT:?}"; : "${PYMOD:?}"
CODE=$(readlink -f "$CODE"); PYARGS=${PYARGS:-}; NSH=${NSH:-1}; K=${SLURM_ARRAY_TASK_ID:-0}
mkdir -p $N
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
unset OPENAI_BASE_URL
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline KCAL_FALLBACK_CACHE=${KCAL_CACHE:-$ROOT/kcal_cache.json} NAMING_MODEL=Qwen/Qwen3-VL-8B-Instruct
cd $CODE/pipeline
EXTRA=""; [ "${SHARD:-0}" = 1 ] && { export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1; EXTRA="--shard $K --nshards $NSH"; }
S0=$(date +%s)
eval "python -u -m $PYMOD $PYARGS $EXTRA"
rc=$?
echo "$(date -Is) nm2_py ${SLURM_JOB_ID:-}_${K} rc=$rc wall $(( $(date +%s) - S0 ))s ${TAG:-} $PYMOD code $(cat $CODE/COMMIT 2>/dev/null)" >> $N/STATUS.log
exit $rc
