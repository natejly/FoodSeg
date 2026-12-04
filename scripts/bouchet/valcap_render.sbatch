#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --job-name=vcap_render
#SBATCH --partition=gpu_rtx6000,gpu_h100
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/valcap/logs/%x-%A_%a.out
# VAL capture (docs/VAL_CAPTURE.md): a WORKER of the throttled render array; same loop as confirmcap_render.sbatch (claim the next scene without a scan, replay the SETTLED nightgen2 scene with the low-ring camera
# path T2: synth.batch --lowring T2 --from-settled, physics not re-run, keep the raw render for the sensor variants) but through eval.valcap (selection: accepted PLATE scenes of set val) and into $OUT = $S/valcap.
# It never reads or writes $S/confirmcap, $S/frozen or any CONFIRM scene.  YIELD: if $OUT/state/YIELD exists the worker finishes its current scene and leaves its slot (the controller writes it while a frz_ job of the sealed run waits for a GPU).
# Every finished render appends one line to $OUT/state/render_times.tsv (sid, arm, rc, seconds, host, gpu, job): the GPU-hour account of the controller.
#   env: CODE (deployed dir), ARMS (T2), OUT ($S/valcap), MANIFEST ($OUT/manifest_val.jsonl, the val-only snapshot)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ARMS=${ARMS:-T2}; OUT=${OUT:-$S/valcap}; MANIFEST=${MANIFEST:-$OUT/manifest_val.jsonl}
WALL_MIN=${WALL_MIN:-180}; NEED_MIN=${NEED_MIN:-25}; TMAX_MIN=${TMAX_MIN:-45}
case "$OUT" in $S/valcap*) ;; *) echo "REFUSED: OUT must be under $S/valcap (got $OUT)"; exit 2;; esac
export PYTHONPATH=$CODE/pipeline
SRCARGS="--manifest $MANIFEST"
JOB=${SLURM_ARRAY_JOB_ID:-$SLURM_JOB_ID}_${SLURM_ARRAY_TASK_ID:-0}
T0=$(date +%s); END=$((T0 + WALL_MIN*60 - 120)); MADE=0; FAILS=0
mkdir -p $OUT/logs $OUT/state
module load miniconda CUDA/12.8.0
source activate $P/envs/synth
cd $CODE/pipeline
GPUNAME=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1 | tr ' ' '_')
echo "code $(cat $CODE/COMMIT) job $JOB host $(hostname) arms '$ARMS' manifest $MANIFEST out $OUT $(date -Is)"
echo "gpu $GPUNAME"
trap 'exit 143' TERM
while :; do
  [ -e $OUT/state/YIELD ] && { echo "YIELD file present: leaving the slot for the sealed run"; break; }
  rem=$(( END - $(date +%s) ))
  [ "$rem" -lt $((NEED_MIN*60)) ] && { echo "time budget used (${rem}s left)"; break; }
  [ "$FAILS" -ge 3 ] && { echo "3 consecutive failures on $(hostname): leaving the slot"; break; }
  ROW=$(python -m eval.valcap claim $SRCARGS --out $OUT --arms "$ARMS" --job $JOB) || { echo "nothing left to claim"; break; }
  SID=$(printf '%s' "$ROW" | cut -f1); ARM=$(printf '%s' "$ROW" | awk -F'\t' '{print $NF}')
  case "$SID" in s992*|s993*) ;; *) echo "REFUSED: $SID is not a validation scene id"; break;; esac
  export TMPDIR=/tmp/vcap_${JOB}_${SID}_${ARM}; mkdir -p $TMPDIR
  mapfile -d '' ARGS < <(python -m eval.valcap cmd --row "$ROW" --arm $ARM --out $OUT --code $CODE)
  tmax=$(( rem/60 - 3 )); [ "$tmax" -gt "$TMAX_MIN" ] && tmax=$TMAX_MIN
  echo "$(date -Is) render $SID arm $ARM (timeout ${tmax}m)"
  t1=$(date +%s)
  timeout ${tmax}m python -m synth.batch "${ARGS[@]}" > $OUT/logs/render_${ARM}_${SID}.log 2>&1; rc=$?
  rm -rf $TMPDIR
  R=$(python -m eval.valcap finish --sid $SID --arm $ARM --out $OUT --rc $rc)
  secs=$(( $(date +%s) - t1 ))
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' $SID $ARM $rc $secs $(hostname) $GPUNAME $JOB >> $OUT/state/render_times.tsv
  echo "$(date -Is) $SID $ARM rc=$rc -> $R in ${secs}s"
  if [ "$R" = done ]; then MADE=$((MADE+1)); FAILS=0; else FAILS=$((FAILS+1)); fi
done
echo "worker $JOB made $MADE"
exit 0
