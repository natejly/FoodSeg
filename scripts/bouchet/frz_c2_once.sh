#!/bin/bash
# frz_c2_once.sh: the ONE-RUN and RE-RUN rules of the replay (frz_c2_tv_submit.sh) and of the arm scorer (frz_c2_arms.sbatch), in ONE place (pre-registration 8.2 item 2 and 8.4).  SOURCED, never run:  . frz_c2_once.sh
# ONE RUN: c2_once_check MARKER WHAT refuses (exit 3) when MARKER exists; c2_once_take MARKER LINE WHAT checks and then creates it atomically (noclobber).  A marker lives BESIDE the output directory it guards (replay:
#   <TV_BASE>/<root>.ONCE, arm scorer: <BASE>/ARMS.ONCE), so that deleting the output directory does not free the root: to defeat the rule one has to delete the output directory AND its marker (a deliberate act that the sealing
#   record names), or edit a sealed script (which every verification of the seal detects).  After NOT TESTED no later run scores any arm on these plates: the arm scorer takes ARMS.ONCE before it scores, and ARMS.ONCE is never deleted.
# RE-RUN (an INFRASTRUCTURE failure only, established from the scheduler's record and never from the output of a cell; at most 2 attempts per cell; the same script, code, configuration and seeds; both logs kept; the first attempt that
#   completes is the result): c2_rerun_gate MARKER JOB LOG refuses (exit 3) unless LOG quotes the COORDINATION.md entry that logged the decision (it starts with the entry's date), JOB is a job id whose sacct record shows at least one
#   task in NODE_FAIL, BOOT_FAIL, PREEMPTED, TIMEOUT (whole-job time-out) or DEADLINE, and no such task was re-run twice already (counted in MARKER); it sets TASKS (comma list of array tasks, 0 for a plain job) and RECORD (the
#   scheduler's lines).  c2_rerun_note MARKER JOB LOG appends the RERUN line.  A FAILED, CANCELLED or OUT_OF_MEMORY task, or an error written into a cell, is not an infrastructure failure and stays what it is.
#   The replay's line is RERUN=1 RERUN_JOB=<id> RERUN_LOG='<entry header>'; the arm scorer's is ARMS_RERUN=1 ARMS_RERUN_JOB=<id> ARMS_RERUN_LOG='<entry header>'.  The launcher never starts a re-run and refuses these variables.
c2_refuse() { echo "REFUSED: $1" >&2; exit "${2:-3}"; }

c2_once_check() {
  [ ! -e "$1" ] || c2_refuse "the marker $1 exists: $2 was started before, and no second one is allowed (8.4); the marker is beside the output directory so that deleting the directory does not free it; to defeat this rule one has to delete the output directory AND this marker, a deliberate act that the sealing record names" 3
}

c2_once_take() {
  c2_once_check "$1" "$3"
  mkdir -p "$(dirname "$1")"
  ( set -o noclobber; echo "$2" > "$1" ) 2>/dev/null || c2_refuse "the marker $1 appeared meanwhile: of two starts only one is allowed" 3
}

c2_rerun_gate() {
  local m=$1 job=$2 log=$3 t n
  [ -s "$m" ] || c2_refuse "RERUN needs the marker $m, which the first run took: there is no first run to re-run" 3
  [[ "$log" =~ ^20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]\  ]] || c2_refuse "the re-run log (RERUN_LOG) must quote the header of the COORDINATION.md entry that logged this re-run before it started (cells, cause, scheduler evidence); it begins with the entry's date, 'YYYY-MM-DD HH:MM ...'" 3
  [[ "$job" =~ ^[0-9]+$ ]] || c2_refuse "the re-run job (RERUN_JOB) must be the job id of the job that failed: an infrastructure re-run is established from the scheduler's record (sacct), never from the output of a cell" 3
  RECORD=$(sacct -X -n -P -j "$job" -o JobID,State,ExitCode,NodeList,Start,End 2>/dev/null) || c2_refuse "sacct could not read job $job: no scheduler evidence, no re-run" 3
  RECORD=$(printf '%s\n' "$RECORD" | awk -F'|' '$2 ~ /^(NODE_FAIL|BOOT_FAIL|PREEMPTED|TIMEOUT|DEADLINE)/' | tr '\n' ';')
  [ -n "$RECORD" ] || c2_refuse "the scheduler's record of job $job shows no task in an infrastructure state (NODE_FAIL, BOOT_FAIL, PREEMPTED, TIMEOUT, DEADLINE): no ground for a re-run (a FAILED, CANCELLED or OUT_OF_MEMORY task, or an error written into a cell, is not an infrastructure failure)" 3
  TASKS=$(printf '%s\n' "$RECORD" | tr ';' '\n' | awk -F'|' 'NF { n = $1; if (n ~ /_/) { sub(/^[0-9]+_/, "", n) } else { n = 0 }; print n }' | sort -un | paste -sd, -)
  for t in ${TASKS//,/ }; do
    n=$(awk -v t="$t" '/^RERUN / { for (i = 1; i <= NF; i++) if ($i ~ /^tasks=/) { k = split(substr($i, 7), a, ","); for (j = 1; j <= k; j++) if (a[j] == t) c++ } } END { print c + 0 }' "$m")
    [ "$n" -lt 2 ] || c2_refuse "task $t was re-run $n times already: at most 2 attempts per cell (8.4)" 3
  done
}

c2_rerun_note() {
  echo "RERUN $(date -Is) job=$2 tasks=$TASKS record=${RECORD// /_} log=$3" >> "$1"
}

# TWO STAGES OF THE ARM SCORER (version 4 of the text).  Stage 1 scores every root; stage 2 follows in the SAME job only if every root passed outright, otherwise it is a second and LAST command issued by a person (the launcher never
# issues it).  The marker ARMS.ONCE (c2_once_take, before anything is written) stays valid in between: stage 1 appends one STAGE1_DONE line when it has finished; stage 2 is taken ONCE by creating the lock file <MARKER>.STAGE2
# atomically (noclobber), so that "stage 1 done, stage 2 not yet run" admits exactly one stage 2, whichever of the two ways starts it, and a second stage 2 is refused.  To defeat it a person has to delete the lock file (the sealing record names it).
c2_stage1_done() {      # MARKER LINE: stage 1 has finished (LINE = its verdict); once
  [ -s "$1" ] || c2_refuse "stage 1 cannot be finished: there is no marker $1 (c2_once_take first)" 3
  ! grep -q '^STAGE1_DONE ' "$1" || c2_refuse "stage 1 was finished before: $1 has a STAGE1_DONE line" 3
  echo "STAGE1_DONE $(date -Is) $2" >> "$1"
}

c2_stage2_take() {      # MARKER LINE WHAT: the one start of stage 2 (in the job of stage 1, or by the person's second command)
  [ -s "$1" ] || c2_refuse "no stage 2 without stage 1: the marker $1 is missing" 3
  grep -q '^STAGE1_DONE ' "$1" || c2_refuse "stage 1 did not finish ($1 has no STAGE1_DONE line): no stage 2" 3
  ( set -o noclobber; echo "$(date -Is) $2" > "$1.STAGE2" ) 2>/dev/null || c2_refuse "the stage 2 lock $1.STAGE2 exists: stage 2 of $3 was started before, and no second stage 2 is allowed; to defeat this rule one has to delete that lock file, a deliberate act that the sealing record names" 3
  echo "STAGE2 $(date -Is) $2" >> "$1"
}
