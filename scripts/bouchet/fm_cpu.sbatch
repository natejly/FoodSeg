#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=06:00:00
#SBATCH --job-name=fm_cpu
#SBATCH --nice=1000
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/famm/logs/%x-%A_%a.out
# Family M CPU stage (never a GPU; low priority: --nice keeps these jobs behind the sealed run's frz_* jobs).
#   env: CODE  ROOT  PYMOD (eval.frozen_run | eval.famm_run | eval.frozen_score ...)  PYARGS (the rest of the command line)  [SHARD=1: append --shard $SLURM_ARRAY_TASK_ID --nshards $NSH]  [KCAL_CACHE (default $ROOT/kcal_cache.json)]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ROOT=${ROOT:?}; PYMOD=${PYMOD:?}; PYARGS=${PYARGS:-}; NSH=${NSH:-1}; K=${SLURM_ARRAY_TASK_ID:-0}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
unset OPENAI_BASE_URL
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$CODE:$CODE/pipeline KCAL_FALLBACK_CACHE=${KCAL_CACHE:-$ROOT/kcal_cache.json} NAMING_MODEL=Qwen/Qwen3-VL-8B-Instruct
cd $CODE/pipeline
EXTRA=""; [ "${SHARD:-0}" = 1 ] && EXTRA="--shard $K --nshards $NSH"
S0=$(date +%s)
python -u -m $PYMOD $PYARGS $EXTRA
rc=$?
echo "$(date -Is) fm_cpu ${SLURM_JOB_ID:-}_${K} rc=$rc wall $(( $(date +%s) - S0 ))s $PYMOD $PYARGS" >> $S/famm/STATUS.log
exit $rc
