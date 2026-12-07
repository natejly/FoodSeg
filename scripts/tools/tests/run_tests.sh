#!/bin/bash
# run_tests.sh - tests of cluster_wait.sh and cluster_eta.sh WITHOUT the cluster.
#   bash scripts/tools/tests/run_tests.sh [-v] [NAME_FILTER]
# A stub `ssh` is put first on PATH. It runs the real remote command locally with stub squeue / sacct that replay the output
# shapes recorded on the cluster (tests/recorded, tests/scenarios; the call number is the poll number). So the real remote
# filter, the real analyzer and the real wait loop are exercised; only the network and Slurm are replaced.
# Exit code 0 when every check passed. Takes about 1-2 minutes (polls are 0.2 s apart here).
set -u
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TOOLS=$(cd "$HERE/.." && pwd)
STUBS=$HERE/stubs; SCEN=$HERE/scenarios
VERBOSE=0; [ "${1:-}" = -v ] && { VERBOSE=1; shift; }
FILTER=${1:-}
TMPROOT=$(mktemp -d "${TMPDIR:-/tmp}/cwtests.XXXXXX"); trap 'rm -rf "$TMPROOT"' EXIT
PASS=0; FAIL=0; FAILED=()
export CW_JITTER_MS=0 CW_ALLOW_FAST=1 CW_SSH_TIMEOUT=2 CW_LOCK_WAIT=30 CW_ETA_RETRY_SLEEP=0.1 TZ=America/Chicago
unset STUB_DELAY

G=            # current group name
OUT=; RC=; NCALLS=0
group() { G=$1; }
want() { [ -z "$FILTER" ] || [[ $G == *$FILTER* ]]; }
pass() { PASS=$(( PASS + 1 )); printf '  ok    %s\n' "$1"; }
fail() {
  FAIL=$(( FAIL + 1 )); FAILED+=("$1"); printf '  FAIL  %s\n' "$1"
  [ -n "${2:-}" ] && printf '        %s\n' "$2"
  [ "$VERBOSE" = 1 ] && printf '%s\n' "$OUT" | sed 's/^/        | /'
}
check() {  # check LABEL CONDITION-EXIT-STATUS [DETAIL]
  if [ "$2" = 0 ]; then pass "$G: $1"; else fail "$G: $1" "${3:-}"; fi
}
is_rc()    { [ "$RC" = "$1" ]; check "exit code $1" $? "got $RC; first lines: $(printf '%s' "$OUT" | head -3 | tr '\n' '|' | cut -c1-300)"; }
has()      { printf '%s\n' "$OUT" | grep -F -q -- "$1"; check "output has '$1'" $? "output: $(printf '%s' "$OUT" | tr '\n' '|' | cut -c1-400)"; }
lacks()    { ! printf '%s\n' "$OUT" | grep -F -q -- "$1"; check "output has no '$1'" $? "output: $(printf '%s' "$OUT" | tr '\n' '|' | cut -c1-400)"; }
calls_eq() { [ "$NCALLS" = "$1" ]; check "exactly $1 ssh call(s)" $? "got $NCALLS"; }
calls_ge() { [ "$NCALLS" -ge "$1" ]; check "at least $1 ssh calls" $? "got $NCALLS"; }
calls_le() { [ "$NCALLS" -le "$1" ]; check "at most $1 ssh calls" $? "got $NCALLS"; }
lines_le() { local n; n=$(printf '%s\n' "$OUT" | wc -l); [ "$n" -le "$1" ]; check "at most $1 output lines (got $n)" $? "$n lines"; }

setup() {  # setup SCENARIO
  WORK=$(mktemp -d "$TMPROOT/t.XXXXXX")
  export STUB_SCENARIO=$SCEN/$1.txt STUB_STATE=$WORK/state STUB_WORK=$WORK/work CW_LOCK=$WORK/lock
  mkdir -p "$STUB_STATE" "$STUB_WORK"
}
subst() { local a; SUBST=(); for a in "$@"; do SUBST+=("${a//@WORK@/$STUB_WORK}"); done; }
run_wait() {  # run_wait SCENARIO args...   (@WORK@ in an argument = this test's scratch directory)
  setup "$1"; shift; subst "$@"
  OUT=$(PATH="$STUBS:$PATH" bash "$TOOLS/cluster_wait.sh" --interval 0.2 "${SUBST[@]}" 2>&1); RC=$?
  NCALLS=$(cat "$STUB_STATE/n" 2>/dev/null || echo 0)
}
run_eta() {  # run_eta SCENARIO args...
  setup "$1"; shift; subst "$@"
  OUT=$(PATH="$STUBS:$PATH" bash "$TOOLS/cluster_eta.sh" "${SUBST[@]}" 2>&1); RC=$?
  NCALLS=$(cat "$STUB_STATE/n" 2>/dev/null || echo 0)
}
sacct_at() { grep -c "^$1 " "$STUB_STATE/sacct.calls" 2>/dev/null; }

# ---------------------------------------------------------------------------------------------------------------------
group normal; if want; then
  echo "[$G] plain job + throttled array, normal completion"
  run_wait normal --jobs 35730001,35730002
  is_rc 0; calls_eq 4; has "exit 0"; has "COMPLETED 5"; has "failed: none"; has "35730002 cw_b [array, 4 tasks]"; lines_le 12
  [ "$(sacct_at 2)" = 0 ]; check "no sacct call while nothing changed (poll 2)" $?
  grep '^3 ' "$STUB_STATE/sacct.calls" | grep -q -- '-j 35730002 '; check "poll 3 asks sacct about the array only (a task ended), not the plain job" $?
  grep '^1 ' "$STUB_STATE/sacct.calls" | grep -q -- '-j 35730002 '; check "poll 1 asks sacct about the array only (baseline), not the running plain job" $?
  has "CST"; has "EST"
fi

group array_fail; if want; then
  echo "[$G] one array task FAILED while others still run"
  run_wait array_fail --jobs 35730010
  is_rc 2; calls_eq 2; has "35730010_1 cw_f FAILED exit 1:0"; has "3 task(s) still queued or running"; has "--ignore-fail"; lacks "eta "; lines_le 12
  run_wait array_fail --jobs 35730010 --ignore-fail
  is_rc 0; calls_eq 4; has "1 failure(s) ignored"; has "COMPLETED 3, FAILED 1"; has "35730010_1 cw_f FAILED exit 1:0"
  run_wait array_fail --jobs 35730010 --eta
  is_rc 2; calls_eq 3; has "eta 35730010 cw_f: 1 of 4 tasks done, 1 failed, median task time 30 s"; has "eta method:"; lines_le 12
fi

group lag; if want; then
  echo "[$G] accounting lags behind the queue: a task that just ended still shows RUNNING in sacct"
  run_wait lag --jobs 35730130
  is_rc 2; calls_eq 3; has "35730130_1 cw_l FAILED exit 1:0"; has "1 task(s) still queued or running"
  [ "$(sacct_at 3)" = 1 ]; check "sacct was asked again at poll 3 although the queue count was unchanged since poll 2" $?
fi

group states; if want; then
  echo "[$G] every failure state ends the wait with exit 2, COMPLETED does not"
  for pair in 35730150:OUT_OF_MEMORY:0:125 35730151:NODE_FAIL:1:0 35730152:PREEMPTED:0:0 35730153:DEADLINE:0:0 35730154:BOOT_FAIL:0:0 35730156:CANCELLED:0:0 35730157:TIMEOUT:0:0; do
    id=${pair%%:*}; rest=${pair#*:}; st=${rest%%:*}; ex=${rest#*:}
    run_wait states --jobs "$id"; is_rc 2; has "$id"; has "$st exit $ex"
  done
  run_wait states --jobs 35730155
  is_rc 0; has "COMPLETED"
  run_wait states --jobs 35730150,35730151,35730152,35730153,35730154,35730155,35730156,35730157 --ignore-fail
  is_rc 0; has "7 failure(s) ignored"; lines_le 12
fi

group dependency; if want; then
  echo "[$G] DependencyNeverSatisfied / cancelled dependent"
  run_wait dependency --chain 35730019,35730020
  is_rc 2; calls_eq 1; has "35730019 cw_dep_a FAILED exit 1:0"; has "35730020 cw_dep_b PENDING (DependencyNeverSatisfied)"; lines_le 12
  run_wait dependency --chain 35730019,35730020 --ignore-fail
  is_rc 0; calls_eq 1; has "2 failure(s) ignored"
  run_wait dependency_cancelled --chain 35730030,35730031
  is_rc 2; calls_eq 1; has "35730031 cw_dep_b CANCELLED exit 0:0"; has "35730030 cw_dep_a FAILED exit 1:0"
fi

group marker; if want; then
  echo "[$G] marker / fail marker"
  run_wait marker --jobs 35730040 --marker @WORK@/DONE
  is_rc 0; calls_eq 3; has "marker exists: $STUB_WORK/DONE"
  run_wait marker --jobs 35730040 --marker @WORK@/DONE --fail-marker @WORK@/FAIL
  is_rc 2; calls_eq 2; has "fail marker exists: $STUB_WORK/FAIL"
  run_wait marker --marker @WORK@/DONE
  is_rc 0; calls_eq 3; has "marker exists"
fi

group hiccup; if want; then
  echo "[$G] one bad poll must never read as 'all jobs gone'"
  run_wait hiccup_a --jobs 35730050
  is_rc 0; calls_eq 6; has "COMPLETED"; lines_le 12
  [ "$NCALLS" -gt 3 ]; check "did NOT stop at the empty squeue of poll 3 (a naive reader would have)" $?
  run_wait hiccup_b --jobs 35730051
  is_rc 0; calls_eq 7; has "COMPLETED"
  run_wait hiccup_c --jobs 35730052
  is_rc 0; calls_eq 5; has "COMPLETED"
  run_wait hiccup_d --jobs 35730053
  is_rc 0; calls_eq 5; has "COMPLETED"
  run_wait hiccup_e --jobs 35730054
  is_rc 0; calls_eq 4; has "COMPLETED"; lacks "nothing matched"
  run_wait hiccup_f --jobs 35730055
  is_rc 0; calls_eq 4; has "COMPLETED 4"
  run_wait hiccup_a --prefix cw_h
  is_rc 0; calls_ge 3; has "COMPLETED"
fi

group connection; if want; then
  echo "[$G] connection down / denied / flaky"
  run_wait down --jobs 35730060 --down-minutes 0.03
  is_rc 3; has "NEEDS THE OWNER"; has "did not answer"; has "Connection timed out"; calls_ge 3; calls_le 40; lines_le 12
  run_wait auth --jobs 35730060 --down-minutes 10
  is_rc 3; calls_eq 2; has "NEEDS THE OWNER"; has "Permission denied"; has "no retry loop"
  run_wait flaky --jobs 35730060 --down-minutes 5
  is_rc 0; calls_eq 5; has "COMPLETED"
  run_wait inconsistent --jobs 35730140 --down-minutes 0.03
  is_rc 3; has "did not answer consistently"; has "NOT treated as finished"; lacks "exit 0"; calls_ge 3; calls_le 40; lines_le 12
  has "35730140 cw_i: RUNNING 1"   # the last confirmed picture is kept, not an untrusted empty one
  run_wait scheduler_down --jobs 35730141 --down-minutes 0.03
  is_rc 3; has "squeue keeps failing"; has "Unable to contact slurm controller"; has "do not resubmit"; calls_ge 3; calls_le 40
fi

group timeout_eta; if want; then
  echo "[$G] time budget used up: exit 4 with the throughput ETA"
  run_wait eta_array --jobs 35730070 --max-minutes 0.02
  is_rc 4; has "exit 4"; has "run the SAME command again"; has "eta 35730070 cw_e: 3 of 6 tasks done, median task time 11 min, about 15 min left at the current concurrency (2 running, 1 pending, throttle 2)"; has "eta method: median sacct Elapsed"; lines_le 12
  run_wait eta_none --jobs 35730071 --max-minutes 0.02
  is_rc 4; has "no estimate yet (no task has finished; 2 running, 2 pending)"; lacks "left at the current concurrency"
fi

group nomatch; if want; then
  echo "[$G] wrong id / wrong prefix"
  run_wait nomatch --jobs 35731111
  is_rc 5; calls_eq 2; has "nothing matched"; has "35731111"
  run_wait nomatch --jobs 35730099,35731111
  is_rc 5; has "35731111"
  run_wait nomatch --prefix zzz_
  is_rc 5; calls_eq 2; has "prefix 'zzz_'"
  run_wait nomatch --prefix zzz_ --marker @WORK@/DONE --max-minutes 0.02
  is_rc 4; lacks "nothing matched"
fi

group prefix; if want; then
  echo "[$G] prefix: late jobs are picked up, foreign jobs ignored, already-ended jobs found"
  run_wait prefix --prefix cw_p
  is_rc 0; calls_eq 5; has "35730104 cw_p_c"; has "35730101 cw_p_a"; has "COMPLETED 3"; lacks "other_x"; lacks "35730103"; lines_le 12
  run_wait prefix_recent --prefix cw_q
  is_rc 0; calls_eq 1; has "COMPLETED 2"; lacks "unrelated"
  run_wait prefix_recent --prefix cw_q --recent-minutes 0
  is_rc 5
fi

group serial; if want; then
  echo "[$G] two waiters share ONE connection: ssh calls never overlap"
  setup serial
  export STUB_DELAY=0.25
  ( PATH="$STUBS:$PATH" bash "$TOOLS/cluster_wait.sh" --interval 0.2 --jobs 35730120 >"$WORK/o1" 2>&1; echo $? >"$WORK/r1" ) &
  ( PATH="$STUBS:$PATH" bash "$TOOLS/cluster_wait.sh" --interval 0.2 --jobs 35730120 >"$WORK/o2" 2>&1; echo $? >"$WORK/r2" ) &
  wait
  unset STUB_DELAY
  OUT=$(cat "$WORK/o1" "$WORK/o2"); RC=$(( $(cat "$WORK/r1") + $(cat "$WORK/r2") )); NCALLS=$(cat "$STUB_STATE/n")
  is_rc 0; calls_ge 5
  sort -k2,2n "$STUB_STATE/calls.log" | awk 'NR > 1 && $2 < pend { bad++ } { pend = $3 } END { exit bad > 0 }'
  check "no two ssh calls overlap in time ($(wc -l <"$STUB_STATE/calls.log") calls)" $?
fi

group usage; if want; then
  echo "[$G] argument checks"
  for bad in "" "--jobs abc" "--jobs 12_3" "--bogus" "--marker relative/path" "--prefix a_b!" "--interval x" "--chain" "--max-minutes -4"; do
    setup normal
    OUT=$(PATH="$STUBS:$PATH" bash "$TOOLS/cluster_wait.sh" $bad 2>&1); RC=$?; NCALLS=0
    [ "$RC" = 64 ]; check "usage error (64) for '${bad:-no arguments}'" $? "got $RC: $(printf '%s' "$OUT" | head -1)"
  done
  OUT=$(bash "$TOOLS/cluster_wait.sh" --help 2>&1); RC=$?; is_rc 0; has "Exit codes"
  OUT=$(bash "$TOOLS/cluster_eta.sh" 2>&1); RC=$?; is_rc 64
fi

group clamps; if want; then
  echo "[$G] limits: budget at most 115 min (a background command may run 2 h), interval at least 15 s (outside test mode)"
  setup clamp; cwd_before=$(mktemp -d "$TMPROOT/cwd.XXXXXX")
  OUT=$(cd "$cwd_before" && CW_ALLOW_FAST=0 PATH="$STUBS:$PATH" bash "$TOOLS/cluster_wait.sh" --interval 5 --max-minutes 500 --marker "$STUB_WORK/DONE" 2>&1); RC=$?; NCALLS=$(cat "$STUB_STATE/n")
  is_rc 0; calls_eq 1; has "interval raised to 15 s"; has "budget lowered to 115 min"; has "of 115 min"
  [ -z "$(ls -A "$cwd_before")" ]; check "no stray file is left in the working directory (an awk printf redirect once created a file named 115)" $?
  setup clamp
  OUT=$(CW_ALLOW_FAST=0 PATH="$STUBS:$PATH" bash "$TOOLS/cluster_wait.sh" --interval 20 --max-minutes 110 --marker "$STUB_WORK/DONE" 2>&1); RC=$?
  is_rc 0; lacks "raised to 15"; lacks "lowered to 115"; has "of 110 min"
fi

group state_file; if want; then
  echo "[$G] --state-file is written at every poll and at the end"
  setup hiccup_a
  ( PATH="$STUBS:$PATH" bash "$TOOLS/cluster_wait.sh" --interval 0.6 --jobs 35730050 --state-file "$WORK/state.txt" >"$WORK/o" 2>&1; echo $? >"$WORK/r" ) &
  sleep 1.0
  OUT=$(cat "$WORK/state.txt" 2>/dev/null); RC=0
  has "status: waiting, poll"; has "35730050 cw_h: RUNNING 1"; has "counts: RUNNING 1"
  wait
  OUT=$(cat "$WORK/state.txt" 2>/dev/null)
  has "status: finished, exit 0"; has "counts: COMPLETED 1"
fi

group many; if want; then
  echo "[$G] many ids: still at most 12 lines"
  setup normal
  ids=$(seq 35740001 35740030 | paste -sd,)
  { echo "@squeue 1"; echo "@sacct 1"; for i in $(seq 35740001 35740030); do echo "$i|cw_many|COMPLETED|0:0|00:01:00|2026-12-04T13:10:00"; done; } >"$WORK/many.txt"
  export STUB_SCENARIO=$WORK/many.txt
  OUT=$(PATH="$STUBS:$PATH" bash "$TOOLS/cluster_wait.sh" --interval 0.2 --jobs "$ids" 2>&1); RC=$?; NCALLS=$(cat "$STUB_STATE/n")
  is_rc 0; calls_eq 1; has "COMPLETED 30"; has "and 27 more job ids"; lines_le 12
fi

group safety; if want; then
  echo "[$G] the remote side reads job states only; the ssh form is the owner's"
  source "$TOOLS/cluster_lib.sh"
  cw_remote_is_states_only; check "remote script uses no file-reading / job-touching command (cat tail scontrol sstat sbatch scancel ...)" $?
  W_IDS=(1); W_PFX=x; W_MK=(/a); W_FMK=(); W_PREV=; W_FORCE=0; W_RECENT=5
  cw_remote_script | grep -o -E '\b(squeue|sacct|test)\b' | sort -u | paste -sd' ' | grep -q '^sacct squeue test$'; check "it calls exactly squeue, sacct and test -e" $?
  run_wait normal --jobs 35730001,35730002
  [ "$(head -1 "$STUB_STATE/args.log")" = "1 -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet" ]
  check "ssh form is exactly: ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet '<cmds>'" $? "$(head -1 "$STUB_STATE/args.log")"
fi

group real_replay; if want; then
  echo "[$G] REAL recorded polls (array with throttle, FAILED 3:0, TIMEOUT, auto-cancelled dependent, CANCELLED by uid)"
  run_wait real_replay --jobs 35729701
  is_rc 0; calls_eq 5; has "COMPLETED 6"
  run_wait real_replay --jobs 35729701,35729704
  is_rc 2; calls_eq 5; has "35729704 cw_rec_to TIMEOUT exit 0:0"
  run_wait real_replay --jobs 35729702
  is_rc 2; calls_eq 1; has "35729702 cw_rec_fail FAILED exit 3:0"
  run_wait real_replay --jobs 35729703
  is_rc 2; has "35729703 cw_rec_dep CANCELLED"
  run_wait real_replay --jobs 35729705
  is_rc 2; has "35729705 cw_rec_cancel CANCELLED"
  # a prefix watch takes what is queued at the first poll (the array and the TIMEOUT job); jobs that had already ended
  # (35729702 FAILED, 35729703 / 35729705 CANCELLED) are only looked up when nothing of the prefix is queued
  run_wait real_replay --jobs 35729701 --prefix cw_rec_ --ignore-fail
  is_rc 0; has "COMPLETED 6"; has "TIMEOUT 1"; lacks "35729702"
fi

group eta_cli; if want; then
  echo "[$G] cluster_eta.sh"
  run_eta real_eta --jobs 35729701
  is_rc 0; calls_eq 1; has "35729701 cw_rec_arr: 2 of 6 tasks done, median task time 20 s, about 35 s left at the current concurrency (2 running, 2 pending, throttle 2)"; has "method:"
  run_eta eta_array --jobs 35730070
  is_rc 0; has "3 of 6 tasks done, median task time 11 min, about 15 min left"; lines_le 6
  run_eta eta_none --jobs 35730071
  is_rc 0; has "no estimate yet (no task has finished; 2 running, 2 pending)"
  run_eta eta_chain --jobs 35730074,35730075
  is_rc 0; has "35730074 cw_a: 3 of 4 tasks done, median task time 10 min, about 6.0 min left"; has "35730075 cw_b: 2 of 4 tasks done, median task time 5.0 min, about 9.0 min left"; has "slowest of 2 parallel jobs): about 9m00s"
  run_eta eta_chain --chain 35730074,35730075
  is_rc 0; has "chain of 2 stages, stages added): about 15m00s"
  run_eta eta_chain --chain 35730074,35730075,35730076
  is_rc 0; has "35730076 cw_c: no estimate yet (waiting in the queue, reason Dependency)"; has "total: no estimate yet (no throughput basis for 35730076); the part with a basis needs about 15m00s"
  run_eta nomatch --jobs 35731111
  is_rc 5; has "nothing matched"
  run_eta down --jobs 35730060
  is_rc 3; has "NEEDS THE OWNER"
fi

group push_clean; if want; then
  echo "[$G] push_clean.sh + push_clean_lib.py on toy repositories: owner address, redaction list, pinned allow list, verification (python unittest; about 2 min)"
  OUT=$(cd "$HERE" && python3 -m unittest test_push_clean 2>&1); RC=$?
  is_rc 0; has "OK"; lacks "FAILED"; has "Ran "
  # deliberate-defect run (mutants of the new logic; each must make the suite fail): python3 scripts/tools/tests/run_mutants.py
fi

echo
if [ "$FAIL" = 0 ]; then echo "ALL PASSED: $PASS checks"; exit 0; fi
echo "FAILED: $FAIL of $((PASS + FAIL)) checks"; printf '  - %s\n' "${FAILED[@]}"; exit 1
