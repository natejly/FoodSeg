#!/bin/bash
#SBATCH --job-name=szp_pre
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=02:00:00
#SBATCH --nice=500
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sizepolicy/logs/%x-%A_%a.out
# Identity pre-flight (docs/SIZE_POLICY.md 0.10): array task K of N runs its share of the pre-flight cells (sealed plates, stock and T2 capture) through BOTH entries of eval.szp_run:
# `meal` and `main` (the sealed run's call), both with --force-all (also checks that the forced-carve volume equals the stock volume on gate-on scenes).  The gate job grades both against the published GTM arms.
#   env: CODE  CELLS (pre-flight cells file)  PRE (output root, default $S/sizepolicy/preflight)  NSH (array size)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; CELLS=${CELLS:?}; PRE=${PRE:-$S/sizepolicy/preflight}; NSH=${NSH:?}; K=${SLURM_ARRAY_TASK_ID:-0}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT) SZP_COMMIT=$(cat $CODE/COMMIT) KCAL_FALLBACK_CACHE=$PRE/kcal_cache.json
export SZP_WORK=$S/sizepolicy/work/pre_${SLURM_JOB_ID:-0}_$K
export PYTHONPATH=$CODE:$CODE/pipeline
mkdir -p $PRE/meal $PRE/main $SZP_WORK; cd $CODE/pipeline
S0=$(date +%s); RC=0
python -u -m eval.szp_run --cells $CELLS --out $PRE/meal --entry meal --force-all --retry-errors --shard $K/$NSH || RC=$?
python -u -m eval.szp_run --cells $CELLS --out $PRE/main --entry main --force-all --retry-errors --shard $K/$NSH || RC=$?
rm -rf $SZP_WORK
echo "$(date -Is) szp_pre ${SLURM_JOB_ID:-}_$K rc=$RC wall $(( $(date +%s) - S0 ))s code=$(cat $CODE/COMMIT)" >> $S/sizepolicy/STATUS.log
exit 0
