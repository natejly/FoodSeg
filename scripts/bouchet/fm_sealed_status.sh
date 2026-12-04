#!/bin/bash
# MAIN/famM-sealed: one-line status of the family-M trigger and chain.  Runs on the cluster login node (bash, squeue, sacct, ls, cat, stat only; no python).  It reads no content of the sealed run:
# file existence, job states and counts only.   Prints one line:  FM_STATE=<state> now=... trigger=<id>:<state> heartbeat_age_s=... run_done=<0|1> fired_at=... last_job=... last_state=... bad=<n> chain=<name:state=count,...>
#   FM_STATE: WAITING (trigger alive, not fired) | FIRING (lock taken, chain not yet recorded) | FIRED (chain submitted, not finished) | FINISHED (last job COMPLETED and score_rows present) |
#             FAILED_PARTIAL | FAILED_NOROWS | TRIGGER_DEAD | NOT_FIRED (deadline passed without RUN_DONE) | UNKNOWN (squeue / sacct failed: treat as no information)
#   bad = number of chain jobs (array tasks count one each) in a failed state since the trigger fired.
#   env: FM_TRIGGER_DIR (default $S/famm/trigger)  OUT (default $S/famm/sealed/main)  FM_CONFIRM_ROOT (default $S/frozen/confirm)
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
TDIR=${FM_TRIGGER_DIR:-$S/famm/trigger}; OUT=${OUT:-$S/famm/sealed/main}; CONFIRM=${FM_CONFIRM_ROOT:-$S/frozen/confirm}
ME=$(id -un); NOW=$(date +%s)
jstate() {   # state of one job id (squeue, then sacct); UNKNOWN when the calls fail, GONE when neither knows the id
  local id=$1 q rc a
  q=$(squeue -h -j "$id" -o %T 2>&1); rc=$?
  if [ $rc -eq 0 ] && [ -n "$q" ]; then echo "${q%%$'\n'*}"; return; fi
  if [ $rc -eq 0 ] || echo "$q" | grep -q 'Invalid job id'; then
    a=$(sacct -j "$id" -X -n -P --format=State 2>&1); rc=$?
    if [ $rc -eq 0 ] && [ -n "$a" ]; then a=$(echo "$a" | head -n1); echo "${a%% *}"; return; fi
    if [ $rc -eq 0 ]; then echo GONE; return; fi
  fi
  echo UNKNOWN
}
TJ=$(cat "$TDIR/TRIGGER_JOB" 2>/dev/null); ts=NONE; [ -n "$TJ" ] && ts=$(jstate "$TJ")
HB=-; [ -f "$TDIR/heartbeat" ] && HB=$(( NOW - $(stat -c %Y "$TDIR/heartbeat") ))
RD=0; [ -e "$CONFIRM/RUN_DONE" ] && RD=1
FA=$(cat "$TDIR/FIRED_AT" 2>/dev/null); LAST=$(cat "$OUT/LAST_JOB" 2>/dev/null)
state=WAITING; bad=0; chain=-; lst=-
if [ -e "$TDIR/FAILED_PARTIAL" ]; then
  state=FAILED_PARTIAL
elif [ -e "$TDIR/DONE" ]; then
  state=FIRED
  rows=$(sacct -S "$FA" -u "$ME" -X -n -P --name=fm_prep,fm_m,fm_mprice,fm_scoreM --format=JobID,JobName,State 2>&1); rc=$?
  if [ $rc -ne 0 ]; then
    state=UNKNOWN
  else
    chain=$(echo "$rows" | awk -F'|' 'NF>=3 {split($3,a," "); k=$2":"a[1]; c[k]++} END{for(k in c) printf "%s=%d,", k, c[k]}')
    bad=$(echo "$rows" | awk -F'|' 'NF>=3 && $3 ~ /^(FAILED|TIMEOUT|CANCELLED|NODE_FAIL|OUT_OF_MEMORY|BOOT_FAIL|DEADLINE|PREEMPTED|REVOKED)/' | wc -l)
    [ -n "$LAST" ] && lst=$(jstate "$LAST")
    if [ "$lst" = COMPLETED ]; then
      if [ -s "$OUT/score_rows/rows_items.csv" ] && [ -s "$OUT/score_rows/rows_scenes.csv" ]; then state=FINISHED; else state=FAILED_NOROWS; fi
    elif [ "$lst" = UNKNOWN ]; then
      state=UNKNOWN
    fi
  fi
elif [ -d "$TDIR/lock" ]; then
  state=FIRING
else
  case "$ts" in
    RUNNING|PENDING|CONFIGURING|COMPLETING|REQUEUED|SUSPENDED) state=WAITING;;
    COMPLETED) if [ -e "$TDIR/NOT_FIRED_DEADLINE" ]; then state=NOT_FIRED; else state=TRIGGER_DEAD; fi;;
    UNKNOWN) state=UNKNOWN;;
    *) state=TRIGGER_DEAD;;
  esac
fi
echo "FM_STATE=$state now=$(date -Is) trigger=${TJ:--}:$ts heartbeat_age_s=$HB run_done=$RD fired_at=${FA:--} last_job=${LAST:--} last_state=$lst bad=$bad chain=${chain:--}"
