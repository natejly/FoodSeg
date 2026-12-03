#!/bin/bash
#SBATCH --job-name=plating_gen
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --nice=500
#SBATCH --array=0-11%3
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/plating/logs/%x-%A_%a.out
# Matched tidy / natural generation (docs/PLATING.md).  For every scene of $PLAN/pairs.tsv in this task's shard, both arms are rendered from the same plan entry, id, seed, recipe v2 and sensor
# profile into $S/plating/gen_tidy (the default MPM settle) and $S/plating/gen_natural (--plating natural); the tidy arm goes first so a half-done scene is never natural-only.
# Resumable (a scene with gt.json is skipped).  One GPU array, at most 3 tasks at a time (counts as ONE GPU job), gpu_rtx6000 only.  env: CODE (deployed tree with the plating commit), PLAN, ARMS (default "tidy natural"; add heaped for the dose-response arm).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; PLAN=${PLAN:-$S/plating/plan}; NSHARD=${NSHARD:-12}; TASK=${SLURM_ARRAY_TASK_ID:-0}
module load miniconda CUDA/12.8.0 >/dev/null 2>&1; source activate $P/envs/synth
export PYTHONPATH=$S/plating/pylibs:${PYTHONPATH:-} PLATING_POSE_CACHE=$S/plating/cache/poses PLATING_FLIP_OK=$S/plating/flip_ok.json                       # pybullet (installed by plating_prep.sbatch)
cd $CODE/pipeline
python - <<'PY' || { echo "pybullet missing: run plating_prep first"; exit 3; }
import pybullet, pybullet_utils.bullet_client
PY
mkdir -p $S/plating/logs
n=0
while IFS=$'\t' read -r sid split layout stratum dish n_items src; do
  n=$((n+1)); [ $(( (n-1) % NSHARD )) -ne $TASK ] && continue
  id=${sid#s}
  if [ "$layout" = crowded ]; then LAY="--mesh-layout crowded --mesh-gap-mm 0.1 0.4"; else LAY="--mesh-margin-mm 7 --mesh-items 2 4"; fi
  for arm in ${ARMS:-tidy natural}; do
    if [ $arm = heaped ] && ! grep -qx "$sid" $PLAN/heaped.txt 2>/dev/null; then continue; fi      # heaped only for the scenes listed in $PLAN/heaped.txt (a subset)
    ROOT=$S/plating/gen_$arm; [ -f $ROOT/scans/$sid/gt.json ] && { [ $arm = tidy ] || [ "${REMATCH:-0}" != 1 ]; } && continue
    PL=""; A0=""
    if [ $arm != tidy ]; then
      PL="--plating $arm"
      TA=$(python -c "import json;print(json.load(open('$S/plating/gen_tidy/scans/$sid/gt.json'))['provenance']['mesh_only']['attempt'])" 2>/dev/null || echo 0)
      A0="--attempt0 $TA"                                                   # start at the attempt the tidy twin ended on: same dish, cameras and sensor draws
      if [ "${REMATCH:-0}" = 1 ]; then                                       # redo an arm whose attempt differs from its tidy twin's
        NA=$(python -c "import json;print(json.load(open('$ROOT/scans/$sid/gt.json'))['provenance']['mesh_only']['attempt'])" 2>/dev/null || echo -1)
        [ "$NA" = "$TA" ] && continue
        rm -rf $ROOT/scans/$sid $ROOT/specs/$sid $ROOT/raw/$sid
      fi
    fi                  # arms: tidy (default MPM settle), natural, heaped (more stacking / piling)
    export TMPDIR=/tmp/pl_${SLURM_JOB_ID:-0}_${sid}_$arm; mkdir -p $TMPDIR
    t1=$(date +%s)
    timeout 45m python -m synth.batch --assets $PLAN/assets_all.jsonl --root $ROOT --n 1 --start $id --seed 981 --spp 128 --views 24 --preset hard --physics mpm --mpm-time 2.0 \
      --collision-cache $S/nightgen/collision --online-dir $P/data/datasets/online --noise-profile iphone_v2 --mesh-only --mesh-dish alternate --mesh-scale 0.95 1.05 \
      --asset-rejects $P/mf3dplate/asset_rejects.json --mesh-plan $PLAN/plan.json $LAY --keep-raw --no-amodal --recipe v2 --blender $P/blender/blender-4.2.1-linux-x64 $PL $A0 \
      > $S/plating/logs/gen_${arm}_$sid.log 2>&1
    rc=$?; rm -rf $TMPDIR
    echo "$(date -Is) $sid $arm rc=$rc $(( $(date +%s)-t1 ))s $([ -f $ROOT/scans/$sid/gt.json ] && echo ok || echo FAILED)" >> $S/plating/logs/gen_progress.log
  done
done < $PLAN/pairs.tsv
echo "$(date -Is) plating_gen task $TASK done code=$(cat $CODE/COMMIT 2>/dev/null | cut -c1-8)" >> $P/plating/STATUS.md
