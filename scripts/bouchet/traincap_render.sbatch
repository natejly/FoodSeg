#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --job-name=tcap_render
#SBATCH --partition=gpu_rtx6000,gpu_h100
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/traincap/logs/%x-%A_%a.out
# TRAIN capture (docs/TRAIN_DEV.md section 3): a WORKER of the throttled render array; same loop as valcap_render.sbatch (claim the next scene without a scan, replay the SETTLED nightgen2 scene with the low-ring camera
# path T2: synth.batch --lowring T2 --from-settled, physics not re-run, keep the raw render for the sensor variants) through eval.traincap (selection: accepted PLATE scenes of set train) into $OUT = $S/traincap.
# The generation chain is STILL RUNNING while this follows it: before every claim the worker refreshes the train-only manifest snapshot ($OUT/manifest_train.jsonl, atomic; no CONFIRM / val row is parsed) and, when nothing is
# claimable, waits up to IDLE_MAX_S (default 600 s) for the next accepted scene as long as an ng2_gen / ng2_fin job exists, then leaves its slot (the controller submits a new wave when scenes are waiting).
# It never reads or writes $S/confirmcap, $S/frozen or any CONFIRM / val scene; $S/nightgen2 is read-only for it.  Leaves its slot after the current scene when $OUT/state/YIELD exists (another track's GPU job waits) or
# $OUT/state/STOP exists (the controller's GPU budget stop).  Every finished render appends one line to $OUT/state/render_times.tsv (sid, arm, rc, seconds, host, gpu, job): the GPU-hour account.
#   env: CODE (deployed dir), ARMS (T2), OUT ($S/traincap), MANIFEST ($OUT/manifest_train.jsonl), IDLE_MAX_S (600)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ARMS=${ARMS:-T2}; OUT=${OUT:-$S/traincap}; MANIFEST=${MANIFEST:-$OUT/manifest_train.jsonl}; LIVE=${LIVE_MANIFEST:-$S/nightgen2/manifest.jsonl}; IDLE_MAX_S=${IDLE_MAX_S:-600}
WALL_MIN=${WALL_MIN:-180}; NEED_MIN=${NEED_MIN:-25}; TMAX_MIN=${TMAX_MIN:-45}
case "$OUT" in $S/traincap*) ;; *) echo "REFUSED: OUT must be under $S/traincap (got $OUT)"; exit 2;; esac
export PYTHONPATH=$CODE/pipeline
SRCARGS="--manifest $MANIFEST"
JOB=${SLURM_ARRAY_JOB_ID:-$SLURM_JOB_ID}_${SLURM_ARRAY_TASK_ID:-0}
T0=$(date +%s); END=$((T0 + WALL_MIN*60 - 120)); MADE=0; FAILS=0; IDLE_SINCE=0
mkdir -p $OUT/logs $OUT/state
module load miniconda CUDA/12.8.0
source activate $P/envs/synth
cd $CODE/pipeline
GPUNAME=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1 | tr ' ' '_')
echo "code $(cat $CODE/COMMIT) job $JOB host $(hostname) arms '$ARMS' manifest $MANIFEST out $OUT idle_max ${IDLE_MAX_S}s $(date -Is)"
echo "gpu $GPUNAME"
trap 'exit 143' TERM
gen_alive() { local o; o=$(timeout 30 squeue -h -u "$USER" -n ng2_gen,ng2_fin -t PD,R,CF -o %i 2>/dev/null) || return 0; [ -n "$o" ]; }      # a failing squeue counts as alive
while :; do
  [ -e $OUT/state/YIELD ] && { echo "YIELD file present: leaving the slot for another track"; break; }
  [ -e $OUT/state/STOP ] && { echo "STOP file present: leaving the slot"; break; }
  rem=$(( END - $(date +%s) ))
  [ "$rem" -lt $((NEED_MIN*60)) ] && { echo "time budget used (${rem}s left)"; break; }
  [ "$FAILS" -ge 3 ] && { echo "3 consecutive failures on $(hostname): leaving the slot"; break; }
  python -m eval.traincap snapshot --src $LIVE --dst $MANIFEST > $OUT/logs/snapshot_$JOB.last 2>&1 || echo "snapshot failed: $(tail -n 1 $OUT/logs/snapshot_$JOB.last)"
  ROW=$(python -m eval.traincap claim $SRCARGS --out $OUT --arms "$ARMS" --job $JOB)
  if [ $? -ne 0 ] || [ -z "$ROW" ]; then
    now=$(date +%s); [ $IDLE_SINCE -eq 0 ] && IDLE_SINCE=$now
    if gen_alive && [ $((now - IDLE_SINCE)) -lt $IDLE_MAX_S ]; then sleep 60; continue; fi
    echo "nothing left to claim (generation alive: $(gen_alive && echo yes || echo no), idle $((now - IDLE_SINCE)) s)"; break
  fi
  IDLE_SINCE=0
  SID=$(printf '%s' "$ROW" | cut -f1); ARM=$(printf '%s' "$ROW" | awk -F'\t' '{print $NF}')
  case "$SID" in s994*|s995*) ;; *) echo "REFUSED: $SID is not a train scene id"; break;; esac
  export TMPDIR=/tmp/tcap_${JOB}_${SID}_${ARM}; mkdir -p $TMPDIR
  mapfile -d '' ARGS < <(python -m eval.traincap cmd --row "$ROW" --arm $ARM --out $OUT --code $CODE)
  tmax=$(( rem/60 - 3 )); [ "$tmax" -gt "$TMAX_MIN" ] && tmax=$TMAX_MIN
  echo "$(date -Is) render $SID arm $ARM (timeout ${tmax}m)"
  t1=$(date +%s)
  timeout ${tmax}m python -m synth.batch "${ARGS[@]}" > $OUT/logs/render_${ARM}_${SID}.log 2>&1; rc=$?
  rm -rf $TMPDIR
  R=$(python -m eval.traincap finish --sid $SID --arm $ARM --out $OUT --rc $rc)
  secs=$(( $(date +%s) - t1 ))
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' $SID $ARM $rc $secs $(hostname) $GPUNAME $JOB >> $OUT/state/render_times.tsv
  echo "$(date -Is) $SID $ARM rc=$rc -> $R in ${secs}s"
  if [ "$R" = done ]; then MADE=$((MADE+1)); FAILS=0; else FAILS=$((FAILS+1)); fi
done
echo "worker $JOB made $MADE"
exit 0
