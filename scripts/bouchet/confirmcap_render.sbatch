#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --job-name=ccap_render
#SBATCH --partition=gpu_rtx6000,gpu_h100
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/confirmcap/logs/%x-%A_%a.out
# CONFIRM capture (docs/CONFIRM_CAPTURE.md): a WORKER of the throttled array.  Loop: claim the next (arm, scene) without a scan (atomic claim dirs under $OUT/state), re-render the SETTLED
# nightgen2 scene with the camera path of the arm (synth.batch --lowring ARM --from-settled <stock root>; physics is not re-run; the arguments are the stock generation's, built by
# eval.confirmcap cmd), keep the raw render for the sensor variants, record the outcome.  Idempotent: scenes with a scan, a dead marker or a live claim are skipped, so the same command
# can be submitted again when more CONFIRM scenes have been accepted (the manifest is re-read at every claim).  Stops claiming when too little wall time is left for one render.
#   env: CODE (deployed dir, scripts/bouchet/confirmcap_deploy.sh); ARMS (default "T2"); SRC = "manifest" (default: accepted PLATE CONFIRM scenes of $MANIFEST) or "rows:<file>" (validation table of
#        NON-sealed scenes); OUT (default $S/confirmcap, arm k lands in $OUT/<arm>/{specs,scans,raw}/<sid>)
#   submit (normal priority, throttle %6 while generation runs):  export CODE=... ; sbatch --array=0-11%6 --export=ALL scripts/bouchet/confirmcap_render.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ARMS=${ARMS:-T2}; SRC=${SRC:-manifest}; OUT=${OUT:-$S/confirmcap}; MANIFEST=${MANIFEST:-$S/nightgen2/manifest.jsonl}
WALL_MIN=${WALL_MIN:-180}; NEED_MIN=${NEED_MIN:-25}; TMAX_MIN=${TMAX_MIN:-45}
export PYTHONPATH=$CODE/pipeline
case "$SRC" in rows:*) SRCARGS="--rows ${SRC#rows:}";; *) SRCARGS="--manifest $MANIFEST";; esac
JOB=${SLURM_ARRAY_JOB_ID:-$SLURM_JOB_ID}_${SLURM_ARRAY_TASK_ID:-0}
T0=$(date +%s); END=$((T0 + WALL_MIN*60 - 120)); MADE=0; FAILS=0
mkdir -p $OUT/logs
module load miniconda CUDA/12.8.0
source activate $P/envs/synth
cd $CODE/pipeline
echo "code $(cat $CODE/COMMIT) job $JOB host $(hostname) arms '$ARMS' src $SRC out $OUT $(date -Is)"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true
trap 'exit 143' TERM
while :; do
  rem=$(( END - $(date +%s) ))
  [ "$rem" -lt $((NEED_MIN*60)) ] && { echo "time budget used (${rem}s left)"; break; }
  [ "$FAILS" -ge 3 ] && { echo "3 consecutive failures on $(hostname): leaving the slot"; break; }
  ROW=$(python -m eval.confirmcap claim $SRCARGS --out $OUT --arms "$ARMS" --job $JOB) || { echo "nothing left to claim"; break; }
  SID=$(printf '%s' "$ROW" | cut -f1); ARM=$(printf '%s' "$ROW" | awk -F'\t' '{print $NF}')
  export TMPDIR=/tmp/ccap_${JOB}_${SID}_${ARM}; mkdir -p $TMPDIR
  mapfile -d '' ARGS < <(python -m eval.confirmcap cmd --row "$ROW" --arm $ARM --out $OUT --code $CODE)
  tmax=$(( rem/60 - 3 )); [ "$tmax" -gt "$TMAX_MIN" ] && tmax=$TMAX_MIN
  echo "$(date -Is) render $SID arm $ARM (timeout ${tmax}m)"
  t1=$(date +%s)
  timeout ${tmax}m python -m synth.batch "${ARGS[@]}" > $OUT/logs/render_${ARM}_${SID}.log 2>&1; rc=$?
  rm -rf $TMPDIR
  R=$(python -m eval.confirmcap finish --sid $SID --arm $ARM --out $OUT --rc $rc)
  echo "$(date -Is) $SID $ARM rc=$rc -> $R in $(( $(date +%s) - t1 ))s"
  if [ "$R" = done ]; then MADE=$((MADE+1)); FAILS=0; else FAILS=$((FAILS+1)); fi
done
echo "worker $JOB made $MADE"
exit 0
