#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --job-name=c2_render
#SBATCH --partition=gpu_rtx6000,gpu_h100
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/%x-%A_%a.out
# CONFIRM-2 capture (docs/CONFIRM2_CAPTURE.md): a WORKER of the throttled render array; same loop as traincap_render.sbatch / vrep_render.sbatch.  Claims the next (scene, capture) without a scan, in the plan's queue order and scene by scene
# (capture 1 = arm T2, then the repeats rep2 and rep3), replays the SETTLED stock scene of the generation tree $OUT/ng with the low-ring camera path (synth.batch --lowring T2 --from-settled for capture 1, `eval.seal2cap batch --rep K` =
# the same with the repeat replacements of eval.valrep for a repeat), physics not re-run, raw frames kept for the sensor variants.  The generation chain is STILL RUNNING while this follows it: before every claim the worker refreshes the
# manifest snapshot ($OUT/manifest_c2.jsonl, atomic) and, when nothing is claimable, waits up to IDLE_MAX_S (600 s) for the next accepted scene as long as a c2_gen / c2_fin job exists, then leaves its slot (the controller submits a new wave).
# Leaves its slot after the current render when $OUT/state/YIELD exists (another track's GPU job waits) or $OUT/state/STOP exists (the GPU budget stop).  Every finished render appends one line to $OUT/state/render_times.tsv
# (sid, arm, rc, seconds, host, gpu, job): the GPU-hour account.  Never reads or writes the first sealed set's trees ($S/nightgen2, $S/confirmcap, $S/frozen) or any other set; sealed scenes: no image is produced or opened here.
#   env: CODE (deployed dir), OUT ($S/seal2), ND ($OUT/ng), ARMS ("T2 rep2 rep3"), QUEUE ($OUT/plan/queue.jsonl), IDLE_MAX_S (600), WALL_MIN (180), SMOKE=1 (smoke-test root: nothing else changes)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; OUT=${OUT:-$S/seal2}; ND=${ND:-$OUT/ng}; PLAN=${PLAN:-$S/seal2/plan}; ARMS=${ARMS:-"T2 rep2 rep3"}; QUEUE=${QUEUE:-$PLAN/queue.jsonl}
MANIFEST=${MANIFEST:-$OUT/manifest_c2.jsonl}; LIVE=${LIVE_MANIFEST:-$ND/manifest.jsonl}; IDLE_MAX_S=${IDLE_MAX_S:-600}
WALL_MIN=${WALL_MIN:-180}; NEED_MIN=${NEED_MIN:-25}; TMAX_MIN=${TMAX_MIN:-45}
case "$OUT" in $S/seal2|$S/seal2/*) ;; *) echo "REFUSED: OUT must be under $S/seal2 (got $OUT)"; exit 2;; esac
export C2_OUT=$OUT C2_ND=$ND C2_PLAN=$PLAN PYTHONPATH=$CODE/pipeline
JOB=${SLURM_ARRAY_JOB_ID:-${SLURM_JOB_ID:-0}}_${SLURM_ARRAY_TASK_ID:-0}
T0=$(date +%s); END=$((T0 + WALL_MIN*60 - 120)); MADE=0; FAILS=0; IDLE_SINCE=0
mkdir -p $OUT/logs $OUT/state
module load miniconda CUDA/12.8.0
source activate $P/envs/synth
cd $CODE/pipeline
GPUNAME=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1 | tr ' ' '_')
echo "code $(cat $CODE/COMMIT) job $JOB host $(hostname) arms '$ARMS' manifest $MANIFEST out $OUT idle_max ${IDLE_MAX_S}s $(date -Is)"
echo "gpu $GPUNAME"
trap 'exit 143' TERM
gen_alive() { local o; o=$(timeout 30 squeue -h -u "$USER" -n c2_gen,c2_fin -t PD,R,CF -o %i 2>/dev/null) || return 0; [ -n "$o" ]; }      # a failing squeue counts as alive
while :; do
  [ -e $OUT/state/YIELD ] && { echo "YIELD file present: leaving the slot for another track"; break; }
  [ -e $OUT/state/STOP ] && { echo "STOP file present: leaving the slot"; break; }
  rem=$(( END - $(date +%s) ))
  [ "$rem" -lt $((NEED_MIN*60)) ] && { echo "time budget used (${rem}s left)"; break; }
  [ "$FAILS" -ge 3 ] && { echo "3 consecutive failures on $(hostname): leaving the slot"; break; }
  python -m eval.seal2cap snapshot --src $LIVE --dst $MANIFEST > $OUT/logs/snapshot_$JOB.last 2>&1 || echo "snapshot failed: $(tail -n 1 $OUT/logs/snapshot_$JOB.last)"
  ROW=$(python -m eval.seal2cap claim --manifest $MANIFEST --out $OUT --arms "$ARMS" --job $JOB --queue $QUEUE)
  if [ $? -ne 0 ] || [ -z "$ROW" ]; then
    now=$(date +%s); [ $IDLE_SINCE -eq 0 ] && IDLE_SINCE=$now
    if gen_alive && [ $((now - IDLE_SINCE)) -lt $IDLE_MAX_S ]; then sleep 60; continue; fi
    echo "nothing left to claim (generation alive: $(gen_alive && echo yes || echo no), idle $((now - IDLE_SINCE)) s)"; break
  fi
  IDLE_SINCE=0
  SID=$(printf '%s' "$ROW" | cut -f1); ARM=$(printf '%s' "$ROW" | awk -F'\t' '{print $NF}')
  case "$SID" in s996*|s997*) ;; *) echo "REFUSED: $SID is not a CONFIRM-2 scene id"; break;; esac
  case "$ARM" in T2|rep2|rep3) ;; *) echo "REFUSED: unknown capture $ARM"; break;; esac
  export TMPDIR=/tmp/c2_${JOB}_${SID}_${ARM}; mkdir -p $TMPDIR
  mapfile -d '' ARGS < <(python -m eval.seal2cap cmd --row "$ROW" --arm $ARM --out $OUT --code $CODE)
  tmax=$(( rem/60 - 3 )); [ "$tmax" -gt "$TMAX_MIN" ] && tmax=$TMAX_MIN
  echo "$(date -Is) render $SID capture $ARM (timeout ${tmax}m)"
  t1=$(date +%s)
  if [ "$ARM" = T2 ]; then timeout ${tmax}m python -m synth.batch "${ARGS[@]}" > $OUT/logs/render_${ARM}_${SID}.log 2>&1; rc=$?
  else timeout ${tmax}m python -m eval.seal2cap batch --rep ${ARM#rep} -- "${ARGS[@]}" > $OUT/logs/render_${ARM}_${SID}.log 2>&1; rc=$?; fi
  rm -rf $TMPDIR
  R=$(python -m eval.seal2cap finish --sid $SID --arm $ARM --out $OUT --rc $rc)
  secs=$(( $(date +%s) - t1 ))
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' $SID $ARM $rc $secs $(hostname) $GPUNAME $JOB >> $OUT/state/render_times.tsv
  echo "$(date -Is) $SID $ARM rc=$rc -> $R in ${secs}s"
  if [ "$R" = done ]; then MADE=$((MADE+1)); FAILS=0; else FAILS=$((FAILS+1)); fi
done
echo "worker $JOB made $MADE"
exit 0
