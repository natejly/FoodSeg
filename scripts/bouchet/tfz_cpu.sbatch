#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=08:00:00
#SBATCH --job-name=tfz_cpu
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/trainfz/logs/%x-%A_%a.out
# TRAIN DEV (track MAIN/traindev; docs/TRAIN_DEV.md section 6; development set, NOT sealed): the FROZEN-1 CPU stages (eval.frozen_run, UNCHANGED), one array task = one shard of the scan list; a copy of scripts/bouchet/vfz_cpu.sbatch
# (MAIN/valdev) with the logs and the status line under $S/trainfz.
#   env: CODE  ROOT  STAGES ("prep" | "lift-a bundle" | "run" ...)  [ARMS]  [CAPS (default T0,T2)]  [NSH = array size]  [POSES (default arkit)]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; V=$S/trainfz
CODE=${CODE:?}; ROOT=${ROOT:?}; STAGES=${STAGES:?}
case "$ROOT" in $S/trainfz/*) ;; *) echo "FATAL: ROOT must be under $S/trainfz (got $ROOT)"; exit 2;; esac
NSH=${NSH:-1}; K=${SLURM_ARRAY_TASK_ID:-0}; CAPS=${CAPS:-T0,T2}; POSES=${POSES:-arkit}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$CODE:$CODE/pipeline KCAL_FALLBACK_CACHE=$ROOT/kcal_cache.json
cd $CODE/pipeline
rc=0; S0=$(date +%s)
for ST in $STAGES; do
  python -u -m eval.frozen_run $ST --root $ROOT --caps $CAPS --arms "${ARMS:-BASE,CAP,SEG,FROZEN1}" ${CAPARG:-} --poses $POSES --shard $K --nshards $NSH || rc=$?
done
echo "$(date -Is) tfz_cpu ${SLURM_JOB_ID:-}_${K} rc=$rc wall $(( $(date +%s) - S0 ))s stages [$STAGES] arms [${ARMS:-}] root $ROOT" >> $V/STATUS.log
exit $rc
