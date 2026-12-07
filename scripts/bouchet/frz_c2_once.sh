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
  RECORD=$(sacct -X -n -P -j "$job" -o JobID,State,ExitCode,NodeList,Start,End,JobName 2>/dev/null) || c2_refuse "sacct could not read job $job: no scheduler evidence, no re-run" 3
  [ -z "$(printf '%s\n' "$RECORD" | awk -F'|' '$7 ~ /_gate$/')" ] || c2_refuse "job $job is the gate job of the launch: a lost gate is never re-run (8.3): its dependents started unchecked, the gate left no record, and the arm scorer's job makes the check itself; no path of the kit submits a gate job except the launcher" 3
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

# GATE RECORD (version 6).  c2_gate_record BASE [SEAL_SHA256] prints ONE line and returns its code:
#   "gate record PASS"     (0)   BASE/GATE_CHECK.json exists, says "outcome": "PASS" and names the sha256 of the seal (the second argument, else the one in BASE/LAUNCH.json), and BASE/GATE_CANCELLED does not exist
#   "gate record missing"  (10)  there is no BASE/GATE_CHECK.json and no BASE/GATE_CANCELLED: the gate job was lost (killed, or its node failed) and its dependents started unchecked, or the launch has no gate yet
#   "gate record FAIL"     (11)  anything else: GATE_CANCELLED exists (the gate cancelled the launch), the record says another outcome or none, it names another seal, there is no seal sha256 to compare it with (the reason goes to stderr)
# A caller that gets "missing" runs `env-check` itself before it does anything (frz_c2_arms.sbatch does) and refuses on a difference; on "FAIL" it refuses.  The marker job (frz_c2_done.sh) writes the word into RUN_DONE as gate_record=...
c2_gate_record() {
  local base=$1 want=${2:-} f="$1/GATE_CHECK.json" outcome sealsha
  if [ -e "$base/GATE_CANCELLED" ]; then echo "$base/GATE_CANCELLED exists: the gate job cancelled this launch" >&2; echo "gate record FAIL"; return 11; fi
  [ -e "$f" ] || { echo "gate record missing"; return 10; }
  [ -n "$want" ] || want=$(sed -n 's/.*"seal_sha256": "\([0-9a-f]*\)".*/\1/p' "$base/LAUNCH.json" 2>/dev/null | head -n 1)
  outcome=$(sed -n 's/.*"outcome": "\([A-Za-z]*\)".*/\1/p' "$f" 2>/dev/null | head -n 1)
  sealsha=$(sed -n 's/.*"seal_sha256": "\([0-9a-f]*\)".*/\1/p' "$f" 2>/dev/null | head -n 1)
  [ "$outcome" = PASS ] || { echo "the record $f says outcome '${outcome:-none}', not PASS" >&2; echo "gate record FAIL"; return 11; }
  [ -n "$want" ] || { echo "no seal sha256 to compare the record with (none given, none in $base/LAUNCH.json)" >&2; echo "gate record FAIL"; return 11; }
  [ "$sealsha" = "$want" ] || { echo "the record $f names another seal (${sealsha:-none}) than $want" >&2; echo "gate record FAIL"; return 11; }
  echo "gate record PASS"
}

# ONE RE-RUN OF STAGE 2 AFTER AN INFRASTRUCTURE FAILURE (version 6; the same rule as a re-run of a cell, 8.4: the scheduler's record, a log that quotes the COORDINATION.md entry, at most 2 attempts).  The lock <MARKER>.STAGE2 that
# c2_stage2_take creates stays for ever; c2_stage2_release MARKER JOB LOG STAGELOG is the ONE way to free it, once per allowed attempt, for exactly one more c2_stage2_take.  The script checks every condition, the person none: the marker
# holds STAGE1_DONE and a STAGE2 line and the lock exists (no release is outstanding); fewer than 2 releases were made; LOG begins with the date of the COORDINATION.md entry that logged the decision; JOB is the job in which stage 2 was
# taken (the scheduler's record shows it running when the STAGE2 line was written) and its record shows an infrastructure state (NODE_FAIL, BOOT_FAIL, PREEMPTED, TIMEOUT, DEADLINE; never FAILED, CANCELLED, OUT_OF_MEMORY); STAGELOG,
# the Slurm log of that job (its name ends in -JOB.out), shows no table of results; $BASE/arms/stage2 does not exist, or is a partial directory without summary_arms.json (a stage 2 that wrote summary_arms.json is never run again).  A partial
# directory is MOVED ASIDE (arms/stage2.aborted_N), the lock is renamed and kept (<MARKER>.STAGE2.released_N), and the marker gets one STAGE2_RERUN line; nothing is deleted.
# c2_stage2_released MARKER succeeds while a release is outstanding (the newest STAGE2_RERUN line is newer than the newest STAGE2 line): the test of a second command that must admit the re-run although stage 2 first ran in the job of stage 1.
c2_stage2_release() {
  local m=$1 job=$2 log=$3 slog=$4 lock="$1.STAGE2" arms out n rec t2 start end aside=none
  arms="$(dirname "$m")/arms"; out="$arms/stage2"
  [ -s "$m" ] || c2_refuse "no stage 2 to release: the marker $m is missing" 3
  grep -q '^STAGE1_DONE ' "$m" || c2_refuse "no stage 2 to release: stage 1 did not finish ($m has no STAGE1_DONE line)" 3
  grep -q '^STAGE2 ' "$m" || c2_refuse "no stage 2 to release: stage 2 was never started ($m has no STAGE2 line); it is simply run" 3
  [ -e "$lock" ] || c2_refuse "the stage 2 lock $lock does not exist: it was released already and stage 2 may be taken once (no second release before that)" 3
  n=$(( $(grep -c '^STAGE2_RERUN ' "$m") + 1 ))
  [ "$n" -le 2 ] || c2_refuse "stage 2 was re-run twice already: at most 2 re-run attempts (8.4)" 3
  [[ "$log" =~ ^20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]\  ]] || c2_refuse "the re-run log (STAGE2_RERUN_LOG) must quote the header of the COORDINATION.md entry that logged this re-run before it started (cause, the scheduler's record, the state of arms/stage2); it begins with the entry's date, 'YYYY-MM-DD HH:MM ...'" 3
  [[ "$job" =~ ^[0-9]+$ ]] || c2_refuse "the job (STAGE2_RERUN_JOB) must be the job id of the job in which stage 2 died: an infrastructure re-run is established from the scheduler's record (sacct), never from the output of the scorer" 3
  rec=$(sacct -X -n -P -j "$job" -o JobID,State,ExitCode,NodeList,Start,End 2>/dev/null) && [ -n "$rec" ] || c2_refuse "sacct could not read job $job: no scheduler evidence, no re-run" 3
  rec=$(printf '%s\n' "$rec" | awk -F'|' -v j="$job" '$1 == j && $2 ~ /^(NODE_FAIL|BOOT_FAIL|PREEMPTED|TIMEOUT|DEADLINE)/' | head -n 1)
  [ -n "$rec" ] || c2_refuse "the scheduler's record of job $job shows no infrastructure state (NODE_FAIL, BOOT_FAIL, PREEMPTED, TIMEOUT, DEADLINE): no ground for a re-run (a FAILED, CANCELLED or OUT_OF_MEMORY job, or an error of the scorer, is not an infrastructure failure)" 3
  t2=$(grep '^STAGE2 ' "$m" | tail -n 1 | cut -d' ' -f2); t2=${t2%[-+][0-9][0-9]:[0-9][0-9]}
  start=$(printf '%s' "$rec" | cut -d'|' -f5); end=$(printf '%s' "$rec" | cut -d'|' -f6)
  awk -v a="$start" -v b="$t2" -v c="$end" 'BEGIN { exit !(a != "" && a != "Unknown" && c != "" && c != "Unknown" && a <= b && b <= c) }' || c2_refuse "job $job is not the job in which stage 2 was taken: the STAGE2 line of $m ($t2) does not lie between the job's start ($start) and end ($end) in the scheduler's record" 3
  [ -f "$slog" ] || c2_refuse "the log of the job ($slog, STAGE2_LOG) is not a file: without it nothing shows that stage 2 printed no table" 3
  case "${slog##*/}" in *-"$job".out) ;; *) c2_refuse "the log $slog is not the log of job $job (its name must end in -$job.out)" 3;; esac
  ! grep -Eq '^(score|run): .*written to |summary_arms|ships:| H1 ' "$slog" || c2_refuse "the log $slog shows a result table or names summary_arms: stage 2 printed its result, and a stage 2 that printed anything is never run again" 3
  if [ -e "$out" ] || [ -L "$out" ]; then
    { [ -d "$out" ] && [ ! -L "$out" ]; } || c2_refuse "$out is not a directory" 3
    [ ! -e "$out/summary_arms.json" ] || c2_refuse "stage 2 left $out/summary_arms.json: a stage 2 that wrote its summary is never run again" 3
    aside="$arms/stage2.aborted_$n"
    [ ! -e "$aside" ] || c2_refuse "$aside exists already" 3
  fi
  { mv -n "$lock" "$lock.released_$n" 2>/dev/null && [ ! -e "$lock" ]; } || c2_refuse "the stage 2 lock $lock could not be renamed (it was released meanwhile, or $lock.released_$n exists): of two releases only one is allowed" 3
  if [ "$aside" != none ]; then mv "$out" "$aside" || { mv "$lock.released_$n" "$lock"; c2_refuse "cannot move $out aside: the lock was put back" 3; }; fi
  echo "STAGE2_RERUN $(date -Is) attempt=$n job=$job record=$(printf '%s' "$rec" | tr ' ' '_') log=$log stage2_log=$slog aside=$aside lock=$lock.released_$n" >> "$m"
}

# CONTRACT FOR THE SECOND COMMAND OF STAGE 2 (frz_c2_arms_stage2.sh; the arm scorer's file, not part of this kit).  After a job of stage 1 whose stage 2 died of an infrastructure failure, c2_stage2_release freed the lock ARMS.ONCE.STAGE2 and appended a
# STAGE2_RERUN line, but the verdict that stage 1 wrote into ARMS.ONCE is still `all_pass`, and a second command refuses after `all_pass` (stage 2 ran in the job of stage 1).  That refusal must be lifted for exactly this case:
#     . "$CODE/scripts/bouchet/frz_c2_once.sh"
#     if c2_stage2_released "$ONCE"; then :      # admitted: a release is outstanding; go on to c2_stage2_take, which takes the lock again, once
#     else  <the refusal after all_pass>;  fi
# c2_stage2_released MARKER returns 0 exactly while a release is outstanding (the newest STAGE2_RERUN line of MARKER is newer than the newest STAGE2 line) and 1 otherwise (no marker, nothing released, or the released stage 2 was taken again); it changes nothing.
# c2_stage2_take then creates the lock again and appends a STAGE2 line, which ends the outstanding state: a second command after that is refused again.
c2_stage2_released() {      # MARKER: a release is outstanding
  [ -s "$1" ] && awk '/^STAGE2 / { s = NR } /^STAGE2_RERUN / { r = NR } END { exit !(r > s) }' "$1"
}

# THE RELEASE OF THE HELD ARM SCORER'S JOB (version 7; text 8.2 items 2 and 5).  The launcher submits the arm scorer's job HELD (sbatch --hold; afterany on the last job of every root's chain and of every root's replay) and writes its id into
# BASE/LAUNCH.json (key "arms"); it never releases it.  c2_arms_release BASE LOG is the ONE way to release it (frz_c2_arms_release.sh), by a person, once every re-run and re-submission that 8.3 and 8.4 allow has been made or declined in writing in
# COORDINATION.md.  It refuses (exit 3; nothing changed, nothing released) unless: LAUNCH.json names the job and the scheduler says it is PENDING and held (squeue: PENDING|JobHeld*); LOG is a file whose FIRST line begins with a date (the header of that
# COORDINATION.md entry, quoted); BASE/ARMS.RELEASED does not exist (the job is released once); every other job of the launch except the marker job has ended (sacct); and no cell or job of the launch ended in NODE_FAIL, BOOT_FAIL, PREEMPTED, TIMEOUT or
# DEADLINE without a logged re-run.  A re-run is logged when a RERUN line of BASE/ARMS.ONCE or of TV_BASE/<root>.ONCE (default <dir of BASE>/tv) names the job (job=) and the array task (tasks=; 0 for a plain job), or a line of LOG begins `rerun` and names
# it; it is declined when a line of LOG begins `declined` and names it (the job id for all its tasks, or <job>_<task>).  The jobs made after the launch (re-runs, re-submissions) are examined too when a line of LOG begins `jobs` and lists their ids.  The
# command prints every such cell or job from the scheduler's record whether it releases or refuses.  It takes BASE/ARMS.RELEASED atomically (noclobber) BEFORE `scontrol release`, so that of several commands only one releases; if scontrol fails the record is
# renamed (ARMS.RELEASED.failed_<time>; nothing is deleted) and the command refuses with exit 4.  The marker job (frz_c2_done.sh) writes the time and the log of the release into RUN_DONE (arms_release=, arms_release_log=).
c2_arms_release() {      # BASE LOG
  local base=$1 log=$2 job mk ids extra rec bad busy held first tvb rel="$1/ARMS.RELEASED"
  [ -s "$base/LAUNCH.json" ] || c2_refuse "there is no $base/LAUNCH.json: no launch whose arm scorer's job could be released" 3
  job=$(sed -n 's/.*"arms": "\([0-9]*\)".*/\1/p' "$base/LAUNCH.json" | head -n 1)
  mk=$(sed -n 's/.*"marker": "\([0-9]*\)".*/\1/p' "$base/LAUNCH.json" | head -n 1)
  [[ "$job" =~ ^[0-9]+$ ]] || c2_refuse "$base/LAUNCH.json names no arm scorer job (key \"arms\"): there is nothing to release" 3
  [ -f "$log" ] || c2_refuse "the log $log is not a file: it quotes the header of the COORDINATION.md entry that says every re-run and re-submission was made or declined in writing" 3
  first=$(head -n 1 "$log")
  [[ "$first" =~ ^20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]\  ]] || c2_refuse "the log must begin with the date of the COORDINATION.md entry (its first line quotes the header: 'YYYY-MM-DD HH:MM ...')" 3
  [ ! -e "$rel" ] || c2_refuse "the arm scorer's job $job was released already ($rel): it is released once" 3
  ids=$(sed -n 's/.*"all_jobs": "\([^"]*\)".*/\1/p' "$base/LAUNCH.json" | head -n 1 | tr ' ' ',')
  extra=$(awk '$1 == "jobs" { for (i = 2; i <= NF; i++) if ($i ~ /^[0-9]+$/) printf ",%s", $i }' "$log")
  rec=$(sacct -X -n -P -j "$ids$extra" -o JobID,State,ExitCode,NodeList,Start,End,JobName 2>/dev/null) && [ -n "$rec" ] || c2_refuse "sacct could not read the jobs of the launch: no scheduler's record, no release" 3
  tvb=${TV_BASE:-$(dirname "$base")/tv}
  bad=$(printf '%s\n' "$rec" | awk -F'|' '$2 ~ /^(NODE_FAIL|BOOT_FAIL|PREEMPTED|TIMEOUT|DEADLINE)/' | while IFS='|' read -r id st ec nl s e nm; do
    j=${id%%_*}; t=0; case "$id" in *_*) t=${id#*_};; esac
    cat "$base/ARMS.ONCE" "$tvb"/*.ONCE 2>/dev/null | awk -v j="$j" -v t="$t" '/^RERUN / { jb = ""; tk = ""; for (i = 1; i <= NF; i++) { if ($i ~ /^job=/) jb = substr($i, 5); if ($i ~ /^tasks=/) tk = substr($i, 7) } if (jb == j) { k = split(tk, a, ","); for (q = 1; q <= k; q++) if (a[q] == t) f = 1 } } END { exit !f }' && continue
    awk -v id="$id" -v j="$j" '{ w = $1; sub(/:$/, "", w) } (w == "declined" || w == "rerun") && ($2 == id || $2 == j) { f = 1 } END { exit !f }' "$log" && continue
    echo "$id $st $nl $s $e $nm"
  done)
  if [ -n "$bad" ]; then echo "cells and jobs of the launch in an infrastructure state (NODE_FAIL, BOOT_FAIL, PREEMPTED, TIMEOUT, DEADLINE) with no logged re-run (job state node start end name):"; echo "$bad" | sed 's/^/  /'
  else echo "no cell or job of the launch ended in an infrastructure state without a logged re-run or a 'declined' line"; fi
  busy=$(printf '%s\n' "$rec" | awk -F'|' -v a="$job" -v m="$mk" '{ j = $1; sub(/_.*/, "", j) } j != a && j != m && $2 !~ /^(COMPLETED|FAILED|CANCELLED|TIMEOUT|NODE_FAIL|BOOT_FAIL|PREEMPTED|DEADLINE|OUT_OF_MEMORY)/ { printf "%s(%s) ", $1, $2 }')
  [ -z "$busy" ] || c2_refuse "jobs that the arm scorer's job waits for have not ended: $busy: it is released only when every one of them has ended (8.2 item 5)" 3
  [ -z "$bad" ] || c2_refuse "the cells and jobs listed above ended in an infrastructure state and have no logged re-run: make the re-run (8.4), or name each in the log with a line 'declined <job>' or 'declined <job>_<task>'" 3
  held=$(squeue -h -j "$job" -o '%T|%r' 2>/dev/null | head -n 1)
  case "$held" in PENDING\|JobHeld*) ;; *) c2_refuse "the arm scorer's job $job is not held (the scheduler says '${held:-nothing}'): it was released, started, cancelled or has ended, so there is nothing to release" 3;; esac
  ( set -o noclobber; echo "ARMS_RELEASED $(date -Is) job=$job log=$log header=${first// /_}" > "$rel" ) 2>/dev/null || c2_refuse "$rel appeared meanwhile: of two releases only one is allowed" 3
  scontrol release "$job" || { mv "$rel" "$rel.failed_$(date +%Y%m%dT%H%M%S)"; c2_refuse "scontrol release $job failed: nothing was released and the record was renamed ($rel.failed_*): the command may be issued again" 4; }
  echo "released the arm scorer's job $job; record $rel: $(cut -c1-300 "$rel")"
}

# A NEW SEAL AFTER TWO CANCELLED ISSUES (version 6).  c2_newseal_check BASE returns 0 only in the one state in which a new seal may be made and issued: the launcher was issued twice (BASE/cancelled_launch_1 holds the first issue), the gate
# cancelled BOTH (GATE_CANCELLED and a GATE_CHECK.json with outcome FAIL and exit 5 or 6 in each place; no LAUNCH_FAILED), no job of either issue except the gate and the marker job ever started (the scheduler's record: CANCELLED, 00:00:00,
# no node), and no new seal was made before (BASE_superseded_1 does not exist).  Otherwise it returns 1 and sets NEWSEAL_WHY.  Once ANY root's first job has started it returns 1 for ever: there is no new seal and no further issue.
c2_newseal_check() {
  local b=$1 d rc ids g mk sa bad
  NEWSEAL_WHY=""
  [ ! -e "${b}_superseded_1" ] || { NEWSEAL_WHY="${b}_superseded_1 exists: a new seal was made once already, and no second one is allowed"; return 1; }
  for d in "$b" "$b/cancelled_launch_1"; do
    { [ -s "$d/LAUNCH.json" ] && [ -s "$d/GATE_CANCELLED" ] && grep -q '"outcome": "FAIL"' "$d/GATE_CHECK.json" 2>/dev/null; } || { NEWSEAL_WHY="$d does not hold a launch that the gate check cancelled (LAUNCH.json, GATE_CANCELLED and GATE_CHECK.json with outcome FAIL): a new seal follows a launcher that was issued twice and cancelled by its gate both times"; return 1; }
    [ ! -e "$d/LAUNCH_FAILED" ] || { NEWSEAL_WHY="$d/LAUNCH_FAILED exists: a launch that failed in the launcher itself is for the planner to clear"; return 1; }
    rc=$(sed -n 's/.*"rc": \([0-9]*\).*/\1/p' "$d/GATE_CHECK.json" | head -n 1)
    case "$rc" in 5|6) ;; *) NEWSEAL_WHY="the gate's record in $d names exit '${rc:-none}': only a difference (5) or a check that could not be completed (6) leads to a new seal"; return 1;; esac
    ids=$(sed -n 's/.*"all_jobs": "\([^"]*\)".*/\1/p' "$d/LAUNCH.json" | head -n 1 | tr ' ' ',')
    g=$(sed -n 's/.*"gate": "\([0-9]*\)".*/\1/p' "$d/LAUNCH.json" | head -n 1); mk=$(sed -n 's/.*"marker": "\([0-9]*\)".*/\1/p' "$d/LAUNCH.json" | head -n 1)
    sa=$(sacct -X -n -P -j "$ids" -o JobID,State,Elapsed,NodeList 2>/dev/null) && [ -n "$sa" ] || { NEWSEAL_WHY="sacct cannot read the jobs of the launch in $d: no evidence that nothing ran, no new seal"; return 1; }
    bad=$(echo "$sa" | awk -F'|' -v g="$g" -v m="$mk" '$1 != g && $1 != m && !($2 ~ /^CANCELLED/ && $3 == "00:00:00" && $4 ~ /^None/) { printf "%s(%s) ", $1, $2 }')
    [ -z "$bad" ] || { NEWSEAL_WHY="jobs of the launch in $d are not 'cancelled and never started' ($bad): something ran, no new seal and no further issue"; return 1; }
  done
}
