#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=12:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/posefix/logs/%x-%j_%a.out
# Sensor-shift check of the FROZEN posefix arms (docs/POSE_DEPTH_REFINE.md section 8): one sensor, one shard of the DEV scene list, every arm in ARMS in order (ident first: it writes the shipped-refinement poses R0
# that the other arms read; combinations reuse the pose-arm cache).  Array over shards:  sbatch --array=0-4 posefix_v3b.sbatch
# env (export in the shell, then `sbatch --export=ALL`):  CODE (deployed tree)  SENSOR (tag prefix, e.g. v3b_nom)  LIST (tdsim<TAB>scan dir lines)  OUT (root, $S/posefix/v3b)  NSHARDS  ARMS (space separated, ident first)
#   optional: GRAV=1 (gravity-anchored copies under OUT/grav/SENSOR, tags SENSOR_ARM_grav, refit under OUT/refit/SENSOR_grav)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; SENSOR=${SENSOR:?}; LIST=${LIST:?}; OUT=${OUT:?}; ARMS=${ARMS:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
SUF=""; G=""
if [ "${GRAV:-0}" = 1 ]; then SUF="_grav"; G="--gravity-anchor --grav-root $OUT/grav/$SENSOR"; fi
export POSEFIX_REFIT=$OUT/refit/${SENSOR}${SUF} POSEFIX_ARMCACHE=$OUT/cache/${SENSOR}${SUF}
mkdir -p $POSEFIX_REFIT $POSEFIX_ARMCACHE
S0=$(date +%s)
for A in $ARMS; do
  python -u -m eval.posefix_arm_v3b run --arm $A --list $LIST --out $OUT/runs --tag ${SENSOR}_${A}${SUF} $G --refit-out $POSEFIX_REFIT --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}
  echo "$(date -Is) posefix_v3b $SENSOR$SUF arm=$A shard ${SLURM_ARRAY_TASK_ID:-0} rc=$? wall $(( $(date +%s) - S0 ))s" >> $P/posefix/STATUS.md
done
