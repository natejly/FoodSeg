#!/bin/bash
#SBATCH --job-name=nightgen_w
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --nice=1000
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/nightgen/logs/%x-%j.out
# One link of a self-resubmitting generation chain (slot SLOT, env NG_TAG, see docs/NIGHTGEN.md).  Loop: claim the next scene of the queue, render it
# (tdsim recipe: hard preset, MPM 2.0 s, 24 views, 128 spp, iphone_v2 LiDAR scan, --mesh-only, planned items from the scene's split, --keep-raw --no-amodal),
# mark it ready for the CPU finisher.  QA, finalize and the manifest are nightgen_fin.sbatch.
# Resubmission: at the START the successor is submitted with --dependency=afterany:<this job>, so a crash, time limit or cancel still continues the chain.
# A successor that finds STOP / deadline / cap / empty queue exits without resubmitting.  Slots whose last 3 links crashed fast halt themselves.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
export NG_TAG=${NG_TAG:-}
ND0=$P/nightgen${NG_TAG:+/$NG_TAG}
source $ND0/config.env                       # CODE_DIR (+ caps); dry/real are separate dirs
CODE=$CODE_DIR
export NG_RECIPE_AWARE=1                     # this code dir understands per-scene recipes (queue_v2.jsonl, docs/SIM_V2.md); older deployed copies never see v2 scenes
source $CODE/scripts/bouchet/nightgen_lib.sh
ROLE=w; SLOT=${SLOT:?}
T0=$(date +%s); END=$((T0 + WALL_MIN*60 - 120)); MADE=0; CLEAN=0; FAILS=0
HOST=$(hostname); PART=${SLURM_JOB_PARTITION:-?}
trap 'rc=$?; echo "$(date +%s) $(( $(date +%s)-T0 )) $MADE $CLEAN" > $ST/slot$SLOT.last; st "exit rc=$rc made=$MADE"' EXIT
trap 'exit 143' TERM
st "start on $HOST ($PART) code $(cat $CODE/COMMIT | cut -c1-8) wall ${WALL_MIN}m"

# crash-loop guard
if [ -f $ST/slot$SLOT.last ]; then
  read -r le ld lm lc < $ST/slot$SLOT.last
  if [ "${ld:-9999}" -lt 600 ] && [ "${lm:-1}" -eq 0 ] && [ "${lc:-0}" -eq 0 ]; then
    echo $(( $(cat $ST/slot$SLOT.crash 2>/dev/null || echo 0) + 1 )) > $ST/slot$SLOT.crash
  else echo 0 > $ST/slot$SLOT.crash; fi
  if [ "$(cat $ST/slot$SLOT.crash)" -ge 3 ]; then st "slot $SLOT HALTED: 3 consecutive links ended in <10 min without a scene (see logs)"; CLEAN=1; exit 0; fi
fi
R=$(stop_reason) && { st "no work: $R"; CLEAN=1; exit 0; }
Q=$(quota_pct); st "scratch quota ${Q:-?} %"
if [ -n "$Q" ] && [ "$Q" -ge "$QUOTA_STOP_PCT" ]; then touch $ND/STOP; st "scratch at $Q % >= $QUOTA_STOP_PCT: STOP written"; CLEAN=1; exit 0; fi

# successor (chain) and finisher watchdog
export SLOT NG_TAG
NEXT=$(sbatch --parsable --job-name=${PFX}_w$SLOT --dependency=afterany:$SLURM_JOB_ID --begin=now+30 --export=ALL $CODE/scripts/bouchet/nightgen_worker.sbatch 2>&1)
st "successor $NEXT submitted (afterany:$SLURM_JOB_ID)"
if [ -z "$(in_queue ${PFX}_fin)" ]; then
  F=$(sbatch --parsable --job-name=${PFX}_fin --export=ALL $CODE/scripts/bouchet/nightgen_fin.sbatch 2>&1); st "finisher was not queued: submitted $F"
fi
reap_claims

module load miniconda CUDA/12.8.0
source activate $P/envs/synth
cd $CODE/pipeline
GPU=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1); st "gpu $GPU"

gen_one() {   # sid attempt split layout seed0
  local sid=$1 att=$2 split=$3 layout=$4 seed=$(( $5 + 1000*$2 )) id=${1#s} t1 t2 rc LAY RECIPE; RECIPE=$(recipe_of $1)
  if [ "$layout" = crowded ]; then LAY="--mesh-layout crowded --mesh-gap-mm $GAP"; else LAY="--mesh-margin-mm 7 --mesh-items 2 4"; fi
  export TMPDIR=/tmp/ng_${SLURM_JOB_ID}_$sid; mkdir -p $TMPDIR
  rm -rf $GEN/scans/$sid $GEN/scans/$sid.tmp $GEN/specs/$sid $GEN/raw/$sid
  local rem=$(( (END - $(date +%s)) / 60 + 1 )); local tmax=$(( rem < TMAX_MIN ? rem : TMAX_MIN ))
  st "gen $sid a$att split $split layout $layout seed $seed recipe ${RECIPE:-v1} (timeout ${tmax}m)"
  t1=$(date +%s)
  timeout ${tmax}m python -m synth.batch --assets $PLANDIR/assets_$split.jsonl --root $GEN \
    --n 1 --start $id --seed $seed --spp 128 --views 24 --preset hard --physics mpm --mpm-time 2.0 \
    --collision-cache $S/nightgen/collision --online-dir $P/data/datasets/online \
    --noise-profile iphone_v2 --mesh-only --mesh-dish alternate --mesh-scale 0.95 1.05 --asset-rejects $P/mf3dplate/asset_rejects.json \
    --mesh-plan $PLANDIR/plan.json $LAY --keep-raw --no-amodal --blender $P/blender/blender-4.2.1-linux-x64 ${RECIPE:+--recipe $RECIPE} > $LOGS/gen_${NG_TAG:+${NG_TAG}_}$sid.a$att.log 2>&1
  rc=$?; t2=$(date +%s); rm -rf $TMPDIR
  local ok=false; [ -f $GEN/scans/$sid/gt.json ] && ok=true
  echo "{\"sid\": \"$sid\", \"attempt\": $att, \"seed\": $seed, \"ok\": $ok, \"rc\": $rc, \"t_start\": $t1, \"t_end\": $t2, \"secs\": $((t2-t1)), \"job\": \"$SLURM_JOB_ID\", \"slot\": $SLOT, \"partition\": \"$PART\", \"host\": \"$HOST\", \"gpu\": \"$GPU\", \"layout\": \"$layout\", \"recipe\": \"${RECIPE:-v1}\", \"gap\": \"$GAP\", \"commit\": \"$(cut -c1-8 $CODE/COMMIT)\"}" > $ST/gen/$sid.a$att.json
  if $ok; then touch $ST/ready/$sid.a$att; MADE=$((MADE+1)); FAILS=0; st "$sid a$att generated in $((t2-t1))s"
  else
    FAILS=$((FAILS+1)); st "$sid a$att FAILED rc=$rc after $((t2-t1))s (log $LOGS/gen_${NG_TAG:+${NG_TAG}_}$sid.a$att.log)"
    rm -rf $GEN/scans/$sid $GEN/scans/$sid.tmp $GEN/raw/$sid
    if [ "$att" -eq 0 ]; then touch $ST/retry/$sid.todo; else touch $ST/dead/$sid.a$att; fi
  fi
}

while :; do
  R=$(stop_reason) && { st "stop: $R"; CLEAN=1; break; }
  rem=$(( END - $(date +%s) ))
  [ "$rem" -lt $((NEED_MIN*60)) ] && { st "time budget used (${rem}s left)"; CLEAN=1; break; }
  [ "$FAILS" -ge 3 ] && { st "3 consecutive generation failures on $HOST: leaving the slot to the next link"; break; }
  J=$(next_sid) || { st "queue empty"; CLEAN=1; break; }
  read -r sid att split layout seed <<< "$J"
  gen_one $sid $att $split $layout $seed
done
