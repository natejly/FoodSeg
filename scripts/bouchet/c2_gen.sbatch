#!/bin/bash
# CONFIRM-2 clone of scripts/bouchet/ng2_worker.sbatch (tools/seal2_clones.py: the original text with the path / prefix substitutions of RULES, nothing else; checked by tests/test_seal2_clones.py)
#SBATCH --job-name=c2_gen
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000,gpu_h100
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --nice=300
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/%x-%A_%a.out
# nightgen2 generation (--nice=300, same priority as the other MAIN GPU arrays; cap %6 never lowered): ONE job array (ng2_gen, `--array=0-N%6`), every task a worker that loops over the queue.  Loop: claim the next scene of $ND/queue.jsonl (atomic mkdir; sets whose
# accepted target is reached are skipped), render it with the nightgen recipe (tdsim recipe: hard preset, MPM settle 2.0 s, 24 views, 128 spp, iphone_v2 noise, --mesh-only, --keep-raw --no-amodal;
# `--recipe v2` for the v2 scenes), mark it ready for the CPU finisher (QA, v3b_nom variant, manifest row).  No resubmission here: the finisher is the watchdog that submits a new array
# when none is queued and work remains.  A task stops claiming 22 min before its wall limit and caps one render at 40 min.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
export NG2_TAG=${NG2_TAG:-}
source /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/ng${NG2_TAG:+/$NG2_TAG}/config.env      # CODE_DIR etc.
CODE=$CODE_DIR
source $CODE/scripts/bouchet/c2_lib.sh
ROLE=w; SLOT=${SLURM_ARRAY_TASK_ID:-0}
T0=$(date +%s); END=$((T0 + WALL_MIN*60 - 120)); MADE=0; FAILS=0
HOST=$(hostname); PART=${SLURM_JOB_PARTITION:-?}
trap 'rc=$?; st "exit rc=$rc made=$MADE"' EXIT
trap 'exit 143' TERM
st "start on $HOST ($PART) code $(cut -c1-8 $CODE/COMMIT) wall ${WALL_MIN}m"
R=$(stop_reason) && { st "no work: $R"; exit 0; }
Q=$(quota_pct); st "scratch quota ${Q:-?} %"
if [ -n "$Q" ] && [ "$Q" -ge "$QUOTA_STOP_PCT" ]; then touch $ND/STOP; st "scratch at $Q % >= $QUOTA_STOP_PCT: STOP written"; exit 0; fi
reap_claims

module load miniconda CUDA/12.8.0
source activate $P/envs/synth
cd $CODE/pipeline
GPU=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1); st "gpu $GPU"

gen_one() {   # sid attempt split layout seed0 set
  local sid=$1 att=$2 split=$3 layout=$4 seed=$(( $5 + 1000*$2 )) set=$6 id=${1#s} t1 t2 rc LAY RECIPE; RECIPE=$(recipe_of $1)
  if [ "$layout" = crowded ]; then LAY="--mesh-layout crowded --mesh-gap-mm $GAP"; else LAY="--mesh-margin-mm 7 --mesh-items 2 4"; fi
  export TMPDIR=/tmp/ng2_${SLURM_ARRAY_JOB_ID:-$SLURM_JOB_ID}_${SLURM_ARRAY_TASK_ID:-0}_$sid; mkdir -p $TMPDIR
  rm -rf $GEN/scans/$sid $GEN/scans/$sid.tmp $GEN/specs/$sid $GEN/raw/$sid
  local rem=$(( (END - $(date +%s)) / 60 + 1 )); local tmax=$(( rem < TMAX_MIN ? rem : TMAX_MIN ))
  st "gen $sid a$att set $set split $split layout $layout seed $seed recipe ${RECIPE:-v1} (timeout ${tmax}m)"
  t1=$(date +%s)
  timeout ${tmax}m python -m synth.batch --assets $PLAN/assets_$set.jsonl --root $GEN \
    --n 1 --start $id --seed $seed --spp 128 --views 24 --preset hard --physics mpm --mpm-time 2.0 \
    --collision-cache $COLL --online-dir $P/data/datasets/online \
    --noise-profile iphone_v2 --mesh-only --mesh-dish alternate --mesh-scale 0.95 1.05 --asset-rejects $POOLDIR/asset_rejects_v2.json \
    --mesh-plan $PLAN/plan.json $LAY --keep-raw --no-amodal --blender $P/blender/blender-4.2.1-linux-x64 ${RECIPE:+--recipe $RECIPE} > $LOGS/gen_${NG2_TAG:+${NG2_TAG}_}$sid.a$att.log 2>&1
  rc=$?; t2=$(date +%s); rm -rf $TMPDIR
  local ok=false; [ -f $GEN/scans/$sid/gt.json ] && ok=true
  echo "{\"sid\": \"$sid\", \"attempt\": $att, \"seed\": $seed, \"ok\": $ok, \"rc\": $rc, \"t_start\": $t1, \"t_end\": $t2, \"secs\": $((t2-t1)), \"job\": \"${SLURM_ARRAY_JOB_ID:-$SLURM_JOB_ID}_${SLURM_ARRAY_TASK_ID:-0}\", \"slot\": ${SLURM_ARRAY_TASK_ID:-0}, \"partition\": \"$PART\", \"host\": \"$HOST\", \"gpu\": \"$GPU\", \"layout\": \"$layout\", \"set\": \"$set\", \"recipe\": \"${RECIPE:-v1}\", \"gap\": \"$GAP\", \"commit\": \"$(cut -c1-8 $CODE/COMMIT)\"}" > $ST/gen/$sid.a$att.json
  if $ok; then touch $ST/ready/$sid.a$att; MADE=$((MADE+1)); FAILS=0; st "$sid a$att generated in $((t2-t1))s"
  else
    FAILS=$((FAILS+1)); st "$sid a$att FAILED rc=$rc after $((t2-t1))s (log $LOGS/gen_${NG2_TAG:+${NG2_TAG}_}$sid.a$att.log)"
    rm -rf $GEN/scans/$sid $GEN/scans/$sid.tmp $GEN/raw/$sid
    if [ "$att" -eq 0 ]; then touch $ST/retry/$sid.todo; else touch $ST/dead/$sid.a$att; fi
  fi
}

while :; do
  R=$(stop_reason) && { st "stop: $R"; break; }
  rem=$(( END - $(date +%s) ))
  [ "$rem" -lt $((NEED_MIN*60)) ] && { st "time budget used (${rem}s left)"; break; }
  [ "$FAILS" -ge 3 ] && { st "3 consecutive generation failures on $HOST: leaving the slot"; break; }
  J=$(next_sid) || { st "queue empty (or all remaining sets done)"; break; }
  read -r sid att split layout seed set <<< "$J"
  gen_one $sid $att $split $layout $seed $set
done
