#!/bin/bash
# MAIN/famM-sealed: LOCAL bounded wait (runs on this machine, one ssh per check) for the family-M trigger and chain; run it as ONE background command.
#   bash scripts/bouchet/fm_sealed_wait.sh [MAX_SECONDS=7000] [INTERVAL_SECONDS=600]
#   env: FAIL_ACK (default 0: number of failed chain jobs that were already looked at; only MORE than that ends the wait)  REMOTE_ENV (tests only: "FM_TRIGGER_DIR=... OUT=... FM_CONFIRM_ROOT=...")  WAIT_LOG
# One check = `ssh ... bash $S/famm/trigger/fm_status.sh` (a copy of fm_sealed_status.sh): file existence, job states and counts of the family-M trigger and chain; nothing of the sealed run is read.
# Exit code (the last line printed is `WAIT_RESULT code=N state=... <status line>`):
#   0  family M finished (last job COMPLETED and score_rows present)         10 window over (call it again)
#   20 failed chain jobs (more than FAIL_ACK) / FAILED_* / dead trigger / deadline passed without a start / lock held for >= 3 checks without a recorded chain
#   30 ssh trouble (a failed check is repeated once after a 60 s pause; the second failure ends the wait), or 3 consecutive UNKNOWN states
MAX=${1:-7000}; IV=${2:-600}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
LOGF=${WAIT_LOG:-/home/nate/data/foodseg_main/famm/sealed_wait.log}
SSH=(ssh -o BatchMode=yes -o ControlMaster=no -o "ControlPath=$HOME/.ssh/cm/%r@%h:%p" bouchet)
END=$(( $(date +%s) + MAX )); ssh_fail=0; unk=0; firing=0; line=""
say() { echo "$(date '+%F %T %Z') $*" >> "$LOGF"; }
done_with() { say "WAIT_RESULT code=$1 state=$2 | $line"; echo "WAIT_RESULT code=$1 state=$2 | $line"; exit "$1"; }
say "wait started: max=${MAX}s interval=${IV}s fail_ack=${FAIL_ACK:-0} remote_env='${REMOTE_ENV:-}'"
while :; do
  out=$(timeout 120 "${SSH[@]}" "${REMOTE_ENV:-} bash $S/famm/trigger/fm_status.sh" 2>&1); rc=$?
  line=$(printf '%s\n' "$out" | grep '^FM_STATE=' | tail -n 1)
  if [ $rc -ne 0 ] || [ -z "$line" ]; then
    ssh_fail=$((ssh_fail+1)); say "check failed rc=$rc ($ssh_fail): $(printf '%s' "$out" | head -c 200 | tr '\n' ' ')"
    if [ $ssh_fail -ge 2 ]; then line="ssh trouble: $(printf '%s' "$out" | head -c 160 | tr '\n' ' ')"; done_with 30 SSH_TROUBLE; fi
    sleep 60; continue
  fi
  ssh_fail=0; say "$line"
  state=${line#FM_STATE=}; state=${state%% *}
  bad=$(printf '%s' "$line" | sed -n 's/.* bad=\([0-9]*\).*/\1/p'); bad=${bad:-0}
  case $state in
    FINISHED) done_with 0 FINISHED;;
    FAILED_PARTIAL|FAILED_NOROWS|TRIGGER_DEAD|NOT_FIRED) done_with 20 "$state";;
    UNKNOWN) unk=$((unk+1)); [ $unk -ge 3 ] && done_with 30 UNKNOWN_3X;;
    FIRING) unk=0; firing=$((firing+1)); [ $firing -ge 3 ] && done_with 20 FIRING_STUCK;;
    *) unk=0; firing=0;;
  esac
  [ "$state" != UNKNOWN ] && unk=0
  if [ "$state" = FIRED ] && [ "$bad" -gt "${FAIL_ACK:-0}" ]; then done_with 20 FAILED_JOBS; fi
  [ "$(date +%s)" -ge "$END" ] && done_with 10 WINDOW_OVER
  rem=$(( END - $(date +%s) )); nap=$IV; [ "$rem" -lt "$nap" ] && nap=$(( rem > 0 ? rem : 1 ))
  sleep "$nap"
done
