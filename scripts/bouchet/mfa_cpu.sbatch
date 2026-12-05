#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --job-name=mfa_cpu
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/mf3d/arms/logs/%x-%A_%a.out
# MF3D ARMS (track MAIN/mf3d-arms; DEVELOPMENT assets, NOT a test result): the FROZEN-1 CPU stages (eval.frozen_run, UNCHANGED), one array task = one shard of the scan list.  A copy of
# scripts/bouchet/vrs_cpu.sbatch (MAIN/valrep) / vfz_cpu.sbatch (MAIN/valdev) with the logs and the status line under $S/mf3d/arms, both captures T0 and T2 as the default and the run-marker check.
#   env: CODE  ROOT  STAGES ("prep run" | "lift-a bundle run" | "run" ...)  [ARMS]  [CAPS (default T0,T2)]  [NSH = array size]  [POSES (default arkit)]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; V=$S/mf3d/arms
CODE=${CODE:?}; ROOT=${ROOT:?}; STAGES=${STAGES:?}; NSH=${NSH:-1}; K=${SLURM_ARRAY_TASK_ID:-0}; CAPS=${CAPS:-T0,T2}; POSES=${POSES:-arkit}
case "$ROOT" in $S/mf3d/arms/*) ;; *) echo "FATAL: ROOT must be under $S/mf3d/arms"; exit 2;; esac
test -e "$ROOT/RUN_MARKER" || { echo "FATAL: $ROOT/RUN_MARKER missing: this job does not belong to a run of mfa_all.sh"; exit 2; }
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$CODE:$CODE/pipeline KCAL_FALLBACK_CACHE=$ROOT/kcal_cache.json
cd $CODE/pipeline
rc=0; S0=$(date +%s)
for ST in $STAGES; do
  python -u -m eval.frozen_run $ST --root $ROOT --caps $CAPS --arms "${ARMS:-BASE,CAP,SEG,FROZEN1}" ${CAPARG:-} --poses $POSES --shard $K --nshards $NSH || rc=$?
done
echo "$(date -Is) mfa_cpu ${SLURM_JOB_ID:-}_${K} rc=$rc wall $(( $(date +%s) - S0 ))s stages [$STAGES] arms [${ARMS:-}] root $ROOT" >> $V/STATUS.log
exit $rc
