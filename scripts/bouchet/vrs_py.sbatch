#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --job-name=vrs_py
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/valrep/pipe/logs/%x-%A_%a.out
# VAL REPEAT pipeline runs (track MAIN/valrep; DEVELOPMENT set, NOT sealed): one python module on the CPU (the scorer `eval.frozen_score`, the family-M stages `eval.famm_run`, the collector `eval.valdev_kcal`).  Never a GPU, never an LLM
# server.  A copy of scripts/bouchet/vfz_py.sbatch (MAIN/valdev) with the logs and the status line under $S/valrep/pipe.
#   env: CODE (the code dir the module is imported from)  ROOT (kcal cache root: $ROOT/kcal_cache.json)  PYMOD  PYARGS  [SHARD=1: append --shard $SLURM_ARRAY_TASK_ID --nshards $NSH]  [TAG (status line label)]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; V=$S/valrep/pipe
CODE=$(readlink -f ${CODE:?}); ROOT=${ROOT:?}; PYMOD=${PYMOD:?}; PYARGS=${PYARGS:-}; NSH=${NSH:-1}; K=${SLURM_ARRAY_TASK_ID:-0}
case "$ROOT" in $S/valrep/*) ;; *) echo "FATAL: ROOT must be under $S/valrep"; exit 2;; esac
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
unset OPENAI_BASE_URL
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline KCAL_FALLBACK_CACHE=${KCAL_CACHE:-$ROOT/kcal_cache.json} NAMING_MODEL=Qwen/Qwen3-VL-8B-Instruct
cd $CODE/pipeline
EXTRA=""; [ "${SHARD:-0}" = 1 ] && { export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1; EXTRA="--shard $K --nshards $NSH"; }
S0=$(date +%s)
eval "python -u -m $PYMOD $PYARGS $EXTRA"
rc=$?
echo "$(date -Is) vrs_py ${SLURM_JOB_ID:-}_${K} rc=$rc wall $(( $(date +%s) - S0 ))s ${TAG:-} $PYMOD code $(cat $CODE/COMMIT 2>/dev/null)" >> $V/STATUS.log
exit $rc
