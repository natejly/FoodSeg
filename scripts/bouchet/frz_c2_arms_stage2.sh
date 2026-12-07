#!/bin/bash
# The second and last command of the arm scorer (CONFIRM2_PREREG 3.7 and 8.2 item 5): stage 2, after the optional repair of 3.7 was made or declined IN WRITING.
# Issued once by a person from the login node, with CODE, BASE and SEAL in the environment (as the launcher gave them to the first job) and the path of the written record:
#   CODE=.. BASE=.. SEAL=.. bash $CODE/scripts/bouchet/frz_c2_arms_stage2.sh RECORD [REPAIR_RECORD.json]
# RECORD: a file that holds the decision (the COORDINATION.md entry or its text: the repair that was made, or that none is made).  REPAIR_RECORD: only if a repair was made (the json of
# eval.c2_arms --repair-record; stage 1 then runs again into a new directory and the CODE given here must be the repaired one).  No comma in a path.
# It refuses: without the record or with an empty one; if stage 1 did not finish; if every root passed stage 1 outright (stage 2 then ran, or was refused, in the job of stage 1) UNLESS that stage 2 died of an
# infrastructure failure there and the kit's release (frz_c2_stage2_release.sh, 8.4: at most twice) was made, which c2_stage2_released shows: this command is then the ONE re-run; if the lock
# $BASE/ARMS.ONCE.STAGE2 exists (the release renames it); if $BASE/arms/stage2 exists (the release moves a partial one aside to arms/stage2.aborted_N; one with a summary_arms.json is never released).  It submits scripts/bouchet/frz_c2_arms.sbatch with ARMS_STAGE=2; that job takes the one stage 2 with c2_stage2_take (a second stage 2 exits 3).
# THE JOB OF STAGE 1 THAT DIED BETWEEN ITS TWO MARKERS (DECISIONS_13 b): the verdict is all_pass (or no_replay) and ARMS.ONCE has no STAGE2 line (and no lock).  The kit's release says of that case "it is simply run" (c2_stage2_release: no STAGE2 line, nothing to release);
# this command admits it under the re-run rule of 8.4 for a job that is no cell, and only then: (1) the scheduler's record of the job named in the first line of ARMS.ONCE (sacct) shows NODE_FAIL, BOOT_FAIL, PREEMPTED, TIMEOUT or DEADLINE, and the
# job was running when the STAGE1_DONE line was written (as the kit's release shows of the job that took stage 2); (2) the first line of the written record is the header of the COORDINATION.md entry that logged the decision (it begins with the date).  It then
# appends one STAGE2_RERUN line (attempt=1, the job, the scheduler's record, the header; aside=none lock=none: nothing to move or rename), so that c2_stage2_released holds until the job takes the lock (c2_stage2_take); a second command after that is refused again.
set -uo pipefail
CODE=${CODE:?CODE is not set (the deployed code directory)}
BASE=${BASE:?BASE is not set (the output base of the launch)}
SEAL=${SEAL:?SEAL is not set (the path of SEAL2.json)}
. "$CODE/scripts/bouchet/frz_c2_once.sh" || { echo "REFUSED: cannot source frz_c2_once.sh" >&2; exit 4; }
RECORD=${1:-}; REPAIR=${2:-}
[ -n "$RECORD" ] || c2_refuse "usage: CODE=.. BASE=.. SEAL=.. bash $0 RECORD [REPAIR_RECORD.json]: the path of the written record of the decision on the optional repair is needed" 2
[ -f "$RECORD" ] && [ -s "$RECORD" ] || c2_refuse "the written record $RECORD is not a non-empty file" 2
if [ -n "$REPAIR" ]; then [ -f "$REPAIR" ] && [ -s "$REPAIR" ] || c2_refuse "the repair record $REPAIR is not a non-empty file" 2; fi
case "$RECORD$REPAIR$CODE$BASE$SEAL" in *,*) c2_refuse "a comma in a path: sbatch --export cannot carry it" 2;; esac
ONCE="$BASE/ARMS.ONCE"
[ -s "$ONCE" ] || c2_refuse "no marker $ONCE: stage 1 has not run" 3
grep -q '^STAGE1_DONE ' "$ONCE" || c2_refuse "stage 1 did not finish ($ONCE has no STAGE1_DONE line): no stage 2" 3
ADMIT=""
if grep -q '^STAGE1_DONE .*verdict=not_all_pass' "$ONCE"; then :
elif c2_stage2_released "$ONCE"; then :
elif ! grep -q '^STAGE2 ' "$ONCE"; then ADMIT=1
else c2_refuse "stage 1 ended with every root passed outright (or with no root that has a replay: verdict no_replay): stage 2 was run (or refused) in the job of stage 1; there is no second command, unless that stage 2 died of an infrastructure failure and the kit's release (frz_c2_stage2_release.sh) was made: no STAGE2_RERUN line newer than the last STAGE2 line is in $ONCE" 3
fi
[ ! -e "$ONCE.STAGE2" ] || c2_refuse "the stage 2 lock $ONCE.STAGE2 exists: stage 2 was started before, and no second stage 2 is allowed" 3
[ ! -e "$BASE/arms/stage2" ] || c2_refuse "the output of stage 2 ($BASE/arms/stage2) exists" 3
[ -f "$CODE/scripts/bouchet/frz_c2_arms.sbatch" ] || c2_refuse "$CODE/scripts/bouchet/frz_c2_arms.sbatch is not a file" 4
if [ -n "$ADMIT" ]; then       # DECISIONS_13 b (see the header): the job of stage 1 died between its two markers
  job=$(awk '$1 == "FIRST" || $1 == "RERUN_START" { j = ""; for (i = 2; i <= NF; i++) if ($i ~ /^job=[0-9]+$/) j = substr($i, 5) } END { print j }' "$ONCE")     # the job that the marker names last: the first run's, or that of the last re-run of stage 1 (its RERUN_START line, frz_c2_arms.sbatch)
  [ -n "$job" ] || c2_refuse "the first line of $ONCE names no job (job=<id>): there is no scheduler's record to show that the job of stage 1 died of an infrastructure failure, no re-run" 3
  first=$(head -n 1 "$RECORD")
  [[ "$first" =~ ^20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]\  ]] || c2_refuse "stage 1 ended with every root passed outright and $ONCE has no STAGE2 line: the job died between its two markers, and this second command is a re-run of a job that is no cell (8.4): the written record $RECORD must begin with the header of the COORDINATION.md entry that logged it (its first line begins with the entry's date, 'YYYY-MM-DD HH:MM ...')" 3
  rec=$(sacct -X -n -P -j "$job" -o JobID,State,ExitCode,NodeList,Start,End 2>/dev/null) && [ -n "$rec" ] || c2_refuse "sacct could not read job $job: no scheduler evidence, no re-run" 3
  rec=$(printf '%s\n' "$rec" | awk -F'|' -v j="$job" '$1 == j && $2 ~ /^(NODE_FAIL|BOOT_FAIL|PREEMPTED|TIMEOUT|DEADLINE)/' | head -n 1)
  [ -n "$rec" ] || c2_refuse "the scheduler's record of job $job shows no infrastructure state (NODE_FAIL, BOOT_FAIL, PREEMPTED, TIMEOUT, DEADLINE): no ground for a re-run (a FAILED, CANCELLED or OUT_OF_MEMORY job, or an error of the scorer, is not an infrastructure failure)" 3
  t1=$(grep '^STAGE1_DONE ' "$ONCE" | tail -n 1 | cut -d' ' -f2); t1=${t1%[-+][0-9][0-9]:[0-9][0-9]}
  start=$(printf '%s' "$rec" | cut -d'|' -f5); end=$(printf '%s' "$rec" | cut -d'|' -f6)
  awk -v a="$start" -v b="$t1" -v c="$end" 'BEGIN { exit !(a != "" && a != "Unknown" && c != "" && c != "Unknown" && a <= b && b <= c) }' || c2_refuse "job $job is not the job in which stage 1 was done: the STAGE1_DONE line of $ONCE ($t1) does not lie between the job's start ($start) and end ($end) in the scheduler's record" 3
  echo "STAGE2_RERUN $(date -Is) attempt=1 job=$job record=$(printf '%s' "$rec" | tr ' ' '_') log=${first// /_} stage2_log=none aside=none lock=none basis=no_STAGE2_line_after_STAGE1_DONE" >> "$ONCE"
  echo "admitted: the job $job of stage 1 died between its two markers (scheduler: $(printf '%s' "$rec" | cut -d'|' -f2)); a STAGE2_RERUN line was written into $ONCE"
fi
JID=$(sbatch --parsable --export="ALL,CODE=$CODE,BASE=$BASE,SEAL=$SEAL,ARMS_STAGE=2,ARMS_RECORD=$RECORD${REPAIR:+,ARMS_REPAIR_RECORD=$REPAIR}" "$CODE/scripts/bouchet/frz_c2_arms.sbatch") || c2_refuse "sbatch refused the submission of stage 2" 6
echo "stage 2 submitted as job $JID (record $RECORD${REPAIR:+, repair record $REPAIR}); it takes the one stage 2 lock $ONCE.STAGE2 and writes $BASE/arms/stage2"
