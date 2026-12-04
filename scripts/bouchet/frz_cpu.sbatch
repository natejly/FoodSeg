#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=08:00:00
#SBATCH --job-name=frz_cpu
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/frozen/logs/%x-%A_%a.out
# FROZEN-1 CPU stages (eval.frozen_run), one array task = one shard of the scan list.
#   env: CODE  ROOT  STAGES ("prep" | "lift-a bundle" | "run" ...)  [ARMS (for run / price)]  [CAPS (default T0,T2)]  [CAPARG (e.g. "--cap R")]  [NSH = array size]  [POSES (default arkit)]
#   submit: export CODE=$S/frozen/code_<sha> ROOT=$S/frozen/dev STAGES="prep" NSH=8; sbatch --array=0-7 --job-name=frz_prep --export=ALL $CODE/scripts/bouchet/frz_cpu.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ROOT=${ROOT:?}; STAGES=${STAGES:?}; NSH=${NSH:-1}; K=${SLURM_ARRAY_TASK_ID:-0}; CAPS=${CAPS:-T0,T2}; POSES=${POSES:-arkit}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$CODE:$CODE/pipeline KCAL_FALLBACK_CACHE=$ROOT/kcal_cache.json
cd $CODE/pipeline
rc=0; S0=$(date +%s)
for ST in $STAGES; do
  python -u -m eval.frozen_run $ST --root $ROOT --caps $CAPS --arms "${ARMS:-BASE,CAP,SEG,FROZEN1}" ${CAPARG:-} --poses $POSES --shard $K --nshards $NSH || rc=$?
done
echo "$(date -Is) frz_cpu ${SLURM_JOB_ID:-}_${K} rc=$rc wall $(( $(date +%s) - S0 ))s stages [$STAGES] arms [${ARMS:-}] root $ROOT" >> $S/frozen/STATUS.md
exit $rc
