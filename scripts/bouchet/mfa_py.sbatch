#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --job-name=mfa_py
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/mf3d/arms/logs/%x-%A_%a.out
# MF3D ARMS (track MAIN/mf3d-arms; DEVELOPMENT assets, NOT a test result): one python module on the CPU (the scorer `eval.frozen_score`, the collector `eval.valdev_kcal`).  Never a GPU, never an LLM server.
# A copy of scripts/bouchet/vrs_py.sbatch (MAIN/valrep) / vfz_py.sbatch (MAIN/valdev) with the logs and the status line under $S/mf3d/arms and the run-marker check.
#   env: CODE (the code dir the module is imported from)  ROOT (kcal cache root: $ROOT/kcal_cache.json)  PYMOD  PYARGS  [TAG (status line label)]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; V=$S/mf3d/arms
CODE=$(readlink -f ${CODE:?}); ROOT=${ROOT:?}; PYMOD=${PYMOD:?}; PYARGS=${PYARGS:-}; K=${SLURM_ARRAY_TASK_ID:-0}
case "$ROOT" in $S/mf3d/arms/*) ;; *) echo "FATAL: ROOT must be under $S/mf3d/arms"; exit 2;; esac
test -e "$ROOT/RUN_MARKER" || { echo "FATAL: $ROOT/RUN_MARKER missing: this job does not belong to a run of mfa_all.sh"; exit 2; }
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
unset OPENAI_BASE_URL
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline KCAL_FALLBACK_CACHE=${KCAL_CACHE:-$ROOT/kcal_cache.json} NAMING_MODEL=Qwen/Qwen3-VL-8B-Instruct
cd $CODE/pipeline
S0=$(date +%s)
eval "python -u -m $PYMOD $PYARGS"
rc=$?
echo "$(date -Is) mfa_py ${SLURM_JOB_ID:-}_${K} rc=$rc wall $(( $(date +%s) - S0 ))s ${TAG:-} $PYMOD code $(cat $CODE/COMMIT 2>/dev/null)" >> $V/STATUS.log
exit $rc
