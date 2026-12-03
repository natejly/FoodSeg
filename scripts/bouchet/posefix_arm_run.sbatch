#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/posefix/logs/%x-%j_%a.out
# Pose + depth refinement study, one arm over a scene list (CPU).  Array over shards: sbatch --array=0-N%K posefix_arm_run.sbatch  (N+1 = NSHARDS).
# env (export in the shell, then `sbatch --export=ALL`; commas break --export=a=b):
#   CODE    deployed tree (git archive + data, file COMMIT)           ARM   arm name registered in eval.posefix_arm_* / posefix_harness.ARMS
#   LIST    scene list (set<TAB>scan dir)                             OUT   output root (use $S/posefix/runs); writes OUT/<tag>/B/<set>/<scene>.json
#   NSHARDS number of shards (= array size)                           DUMP  SAM dump dir (default $S/volseg/dump)      CKPT  learned-correction checkpoint (default volseg/frozen/stack_sam_v2.pkl)
#   optional: ROT_SCALE (e.g. 0.5, rotation-scaled scans, half-root OUT/half unless HALF_ROOT), TAG, EXTRA (further args of `run`), MOD + ARGS (run another module instead, e.g. eval.posefix_resid)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
SH="--shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}"
[ "${SHARDED:-1}" = 0 ] && SH=""
S0=$(date +%s)
if [ -n "${MOD:-}" ]; then
  CMD="python -u -m $MOD ${ARGS:?} $SH"; NAME=$MOD
else
  ARM=${ARM:?}; LIST=${LIST:?}; OUT=${OUT:?}
  CMD="python -u -m eval.posefix_harness run --arm $ARM --list $LIST --out $OUT --dump ${DUMP:-$S/volseg/dump} --ckpt ${CKPT:-$P/volseg/frozen/stack_sam_v2.pkl} $SH"
  [ -n "${ROT_SCALE:-}" ] && CMD="$CMD --rot-scale $ROT_SCALE"
  [ -n "${HALF_ROOT:-}" ] && CMD="$CMD --half-root $HALF_ROOT"
  [ -n "${TAG:-}" ] && CMD="$CMD --tag $TAG"
  [ -n "${EXTRA:-}" ] && CMD="$CMD $EXTRA"
  NAME="arm=$ARM${ROT_SCALE:+ rot=$ROT_SCALE}"
fi
eval "$CMD"
echo "$(date -Is) posefix_arm_run $NAME job ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$? wall $(( $(date +%s) - S0 ))s" >> $P/posefix/STATUS.md
