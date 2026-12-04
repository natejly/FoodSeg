#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=1
#SBATCH --mem=1G
#SBATCH --time=17:00:00
#SBATCH --job-name=fm_trigger
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/famm/logs/%x-%j.out
# MAIN/famM-sealed: ONE small unattended job (1 core) that starts family M on the sealed set by itself the moment the primary run is over (docs/FAMILY_M.md section 7).
#   submit (login node, bash only):  sbatch --parsable --export=ALL $S/famm/trigger/fm_trigger.sbatch      (record the id in $S/famm/trigger/TRIGGER_JOB for fm_sealed_status.sh)
# It polls ONLY for the existence of the marker file $CONFIRM/RUN_DONE (written by the frz_done job, queued afterany behind all five scorers of the primary run) and reads nothing else of the primary run.
# When the marker exists it takes the lock $TDIR/lock (mkdir is atomic) and runs, exactly as docs/FAMILY_M.md section 7 says,
#       bash $CODE/scripts/bouchet/fm_sealed.sh $CODE
# fm_sealed.sh refuses by itself unless RUN_DONE, the primary's score rows, META.json and saved masks exist; it submits the chain fm_prep -> fm_m (array of 56, 2 CPUs, 16 GB, 12 h) -> fm_mprice -> fm_scoreM, all with
# --nice=1000 and all behind nothing of the sealed run (the primary has no job left once RUN_DONE exists); 56 x 2 = 112 CPUs, under the 1500-CPU per-user limit of QOS part_day (docs/FROZEN_AUDIT.md section 6).
# Idempotent: a second start (or a requeue) after the lock was taken, or after $TDIR/DONE was written, does nothing.  If fm_sealed.sh refused BEFORE it submitted anything (a precondition), the lock is released and the
# trigger tries again every RETRY seconds until the deadline; if it failed AFTER the family-M root was marked (RUN_MARKER) it stops and writes $TDIR/FAILED_PARTIAL (a person looks; never a second run on that root).
# Deadline (default 04:00 CST = 05:00 EST on 2026-12-05): without RUN_DONE by then the trigger exits without starting anything ($TDIR/NOT_FIRED_DEADLINE); the Slurm limit (17 h) is the backstop.
# Environment knobs (tests only; production uses none of them): FM_CONFIRM_ROOT FM_TRIGGER_DIR FM_TRIGGER_CODE FM_TRIGGER_POLL FM_TRIGGER_RETRY FM_TRIGGER_DEADLINE (epoch s) OUT NSH
set -uo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${FM_TRIGGER_CODE:-$S/famm/code_951db70b}
CONFIRM=${FM_CONFIRM_ROOT:-$S/frozen/confirm}
TDIR=${FM_TRIGGER_DIR:-$S/famm/trigger}
OUT=${OUT:-$S/famm/sealed/main}
POLL=${FM_TRIGGER_POLL:-60}
RETRY=${FM_TRIGGER_RETRY:-600}
DEADLINE=${FM_TRIGGER_DEADLINE:-$(date -d '2026-12-05 04:00:00 -0600' +%s)}
export FM_CONFIRM_ROOT=$CONFIRM OUT            # fm_sealed.sh reads both; same values as its defaults in production
mkdir -p "$TDIR"
LOG=$TDIR/trigger.log
log() { echo "$(date -Is) fm_trigger ${SLURM_JOB_ID:-nojob}: $*" | tee -a "$LOG"; }
trap 'log "received a termination signal (Slurm time limit or cancel): stopping; this instance started nothing unless a line above says so"; exit 143' TERM INT

fire() {   # 0 = chain submitted, 10 = another start holds the lock, 20 = refused before submitting (retry), 30 = failed after the root was marked (stop)
  if ! mkdir "$TDIR/lock" 2>/dev/null; then
    log "RUN_DONE exists but the lock is held ($(cat "$TDIR/lock/info" 2>/dev/null)): another start has fired or is firing; this one does nothing"
    return 10
  fi
  echo "job ${SLURM_JOB_ID:-nojob} at $(date -Is)" > "$TDIR/lock/info"
  date +%Y-%m-%dT%H:%M:%S > "$TDIR/FIRED_AT"
  log "RUN_DONE exists (file time $(stat -c %y "$CONFIRM/RUN_DONE" 2>/dev/null)): running fm_sealed.sh (CODE=$CODE OUT=$OUT), docs/FAMILY_M.md section 7"
  bash "$CODE/scripts/bouchet/fm_sealed.sh" "$CODE" > "$TDIR/fm_sealed.out" 2>&1
  local rc=$?
  tail -n 6 "$TDIR/fm_sealed.out" | cut -c1-400 | while IFS= read -r l; do log "fm_sealed: $l"; done
  if [ $rc -eq 0 ]; then
    echo "$(date -Is) job ${SLURM_JOB_ID:-nojob} last_job=$(cat "$OUT/LAST_JOB" 2>/dev/null) out=$OUT" > "$TDIR/DONE"
    log "family M chain submitted, last job $(cat "$OUT/LAST_JOB" 2>/dev/null); DONE marker written"
    return 0
  fi
  if [ ! -e "$OUT/RUN_MARKER" ]; then
    rm -f "$TDIR/lock/info" "$TDIR/FIRED_AT"; rmdir "$TDIR/lock"
    log "fm_sealed.sh refused (rc=$rc) before anything was submitted; lock released; trying again in ${RETRY}s"
    return 20
  fi
  echo "$(date -Is) rc=$rc" > "$TDIR/FAILED_PARTIAL"
  log "fm_sealed.sh failed (rc=$rc) AFTER the family-M root $OUT was marked: NOT retrying (a person must look; $TDIR/fm_sealed.out)"
  return 30
}

log "start: code=$CODE confirm=$CONFIRM out=$OUT tdir=$TDIR poll=${POLL}s retry=${RETRY}s deadline=$(date -d @"$DEADLINE" -Is) NSH=${NSH:-default}"
test -f "$CODE/scripts/bouchet/fm_sealed.sh" || { log "FATAL: no deployed code at $CODE"; exit 2; }
last_beat=0
while :; do
  date -Is > "$TDIR/heartbeat"
  if [ -e "$TDIR/DONE" ]; then log "DONE marker exists ($(cat "$TDIR/DONE")): nothing to do"; exit 0; fi
  if [ -e "$TDIR/FAILED_PARTIAL" ]; then log "FAILED_PARTIAL marker exists: nothing to do"; exit 1; fi
  if [ -e "$CONFIRM/RUN_DONE" ]; then
    fire; r=$?
    case $r in 0|10) exit 0;; 30) exit 1;; esac
    nap=$RETRY
  else
    nap=$POLL
    now=$(date +%s)
    if [ $((now - last_beat)) -ge 3600 ]; then log "still waiting for $CONFIRM/RUN_DONE"; last_beat=$now; fi
  fi
  if [ "$(date +%s)" -ge "$DEADLINE" ]; then
    : > "$TDIR/NOT_FIRED_DEADLINE"
    log "deadline $(date -d @"$DEADLINE" -Is) reached without a started family M (RUN_DONE exists: $([ -e "$CONFIRM/RUN_DONE" ] && echo yes || echo no)): exiting without starting anything"
    exit 0
  fi
  sleep "$nap" & wait $!
done
