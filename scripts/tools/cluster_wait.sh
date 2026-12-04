#!/bin/bash
# cluster_wait.sh - ONE background command that blocks until the watched Slurm jobs on Bouchet have finished or failed,
# so that an agent is woken within about a minute of the end. Docs: docs/CLUSTER_WAIT.md. Tests: scripts/tools/tests/run_tests.sh
#
#   bash scripts/tools/cluster_wait.sh --jobs 35725292,35725293 [--max-minutes 110]
#   bash scripts/tools/cluster_wait.sh --prefix vfz_ --marker /nfs/.../valdev/DONE --fail-marker /nfs/.../valdev/FAILED
#
# Exit: 0 done | 2 failure | 3 cluster not reachable (needs the owner) | 4 time budget used up (run it again) | 5 nothing matched | 64 usage
# Prints at most about 12 lines and never any job output, log or score: only ids, names, states, exit codes, times.
set -u
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# shellcheck source=cluster_lib.sh
. "$HERE/cluster_lib.sh" || exit 70

usage() {
  cat <<'EOF'
cluster_wait.sh - wait for Slurm jobs on Bouchet as ONE background command (woken within ~1 minute of the end)

What to watch (combinable; at least one):
  --jobs ID[,ID...]      plain or array job ids (an array id stands for all its tasks)
  --chain ID[,ID...]     like --jobs; the ids are the stages of a dependency chain in order (the ETA adds them up)
  --prefix NAME_PREFIX   every job of yours whose name starts with it (jobs that appear later are picked up too)
  --marker PATH          absolute remote path; its existence means done (exit 0)
  --fail-marker PATH     absolute remote path; its existence means failure (exit 2)
Options:
  --ignore-fail          failed jobs do not end the wait; they are listed at the end (exit 0)
  --max-minutes N        time budget, default 110, at most 115 (a background command may run 2 hours)
  --interval S           seconds between polls, default 50 (45-60 recommended; values below 15 are raised to 15)
  --down-minutes N       exit 3 when the cluster has not answered consistently for N minutes, default 10
  --eta                  also print the throughput ETA when ending with exit 2 (it is always printed on exit 4)
  --state-file PATH      write the same summary locally at every poll (readable without ssh)
  --recent-minutes N     with --prefix: also take jobs of that prefix that ended in the last N minutes, default 10
  --ssh-timeout S        timeout of one ssh call, default 30
Exit codes: 0 every watched job left the queue with no failure state (or the marker exists)
            2 a job ended FAILED / TIMEOUT / NODE_FAIL / OUT_OF_MEMORY / CANCELLED, or is pending with
              DependencyNeverSatisfied (or the fail marker exists)
            3 the cluster could not be reached / did not answer consistently for N minutes: the owner is needed
            4 time budget used up: run the SAME command again, immediately (the ETA is printed)
            5 nothing matched (wrong id or prefix)   64 usage error
EOF
}

die_usage() { printf 'cluster_wait.sh: %s (try --help)\n' "$1" >&2; exit 64; }

# ---- arguments --------------------------------------------------------------------------------------------------------
args=()
for a in "$@"; do case $a in --*=*) args+=("${a%%=*}" "${a#*=}") ;; *) args+=("$a") ;; esac; done
[ ${#args[@]} -gt 0 ] && set -- "${args[@]}" || set --

JOBS=(); CHAIN=0; PREFIX=; MARKERS=(); FMARKERS=()
INTERVAL=50; MAXMIN=110; DOWNMIN=10; IGNORE=0; STATEFILE=; WANT_ETA=0; RECENT=10
add_ids() {
  local list=$1 id; local IFS=,
  for id in $list; do
    cw_is_id "$id" || die_usage "bad job id '$id' (give the plain or array job id, digits only; a task suffix like 123_4 is not accepted)"
    [ -n "${EXPL[$id]:-}" ] || { JOBS+=("$id"); EXPL[$id]=1; }
  done
}
while [ $# -gt 0 ]; do
  case $1 in
    --jobs|--chain) [ $# -ge 2 ] || die_usage "$1 needs a value"; add_ids "$2"; [ "$1" = --chain ] && CHAIN=1; shift 2 ;;
    --prefix) [ $# -ge 2 ] || die_usage "$1 needs a value"; cw_is_prefix "$2" || die_usage "bad prefix '$2' (letters, digits, _ . - only)"; PREFIX=$2; shift 2 ;;
    --marker) [ $# -ge 2 ] || die_usage "$1 needs a value"; cw_is_path "$2" || die_usage "bad marker path '$2' (absolute path, no spaces or quotes)"; MARKERS+=("$2"); shift 2 ;;
    --fail-marker) [ $# -ge 2 ] || die_usage "$1 needs a value"; cw_is_path "$2" || die_usage "bad marker path '$2' (absolute path, no spaces or quotes)"; FMARKERS+=("$2"); shift 2 ;;
    --ignore-fail) IGNORE=1; shift ;;
    --max-minutes) [ $# -ge 2 ] && cw_is_num "$2" || die_usage "--max-minutes needs a number"; MAXMIN=$2; shift 2 ;;
    --interval) [ $# -ge 2 ] && cw_is_num "$2" || die_usage "--interval needs a number of seconds"; INTERVAL=$2; shift 2 ;;
    --down-minutes) [ $# -ge 2 ] && cw_is_num "$2" || die_usage "--down-minutes needs a number"; DOWNMIN=$2; shift 2 ;;
    --recent-minutes) [ $# -ge 2 ] && [[ $2 =~ ^[0-9]+$ ]] || die_usage "--recent-minutes needs a whole number"; RECENT=$2; shift 2 ;;
    --ssh-timeout) [ $# -ge 2 ] && cw_is_num "$2" || die_usage "--ssh-timeout needs a number of seconds"; CW_SSH_TIMEOUT=$2; shift 2 ;;
    --eta) WANT_ETA=1; shift ;;
    --state-file) [ $# -ge 2 ] || die_usage "$1 needs a value"; STATEFILE=$2; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) die_usage "unknown argument '$1'" ;;
  esac
done
[ ${#JOBS[@]} -gt 0 ] || [ -n "$PREFIX" ] || [ ${#MARKERS[@]} -gt 0 ] || [ ${#FMARKERS[@]} -gt 0 ] || die_usage "nothing to watch: give --jobs, --chain, --prefix or --marker"

NOTE=
if [ "${CW_ALLOW_FAST:-0}" != 1 ] && [ "$(cw_calc "$INTERVAL < 15")" = 1 ]; then INTERVAL=15; NOTE="interval raised to 15 s (shared connection); "; fi
if [ "$(cw_calc "$MAXMIN > 115")" = 1 ]; then MAXMIN=115; NOTE="${NOTE}budget lowered to 115 min (a background command may run 2 h); "; fi
INTERVAL_MS=$(cw_calc "$INTERVAL * 1000"); MAXMS=$(cw_calc "$MAXMIN * 60000"); DOWN_MS=$(cw_calc "$DOWNMIN * 60000")
RECHECK_MS=$INTERVAL_MS; [ "$RECHECK_MS" -gt 10000 ] && RECHECK_MS=10000

CW_TMP=$(mktemp -d "${TMPDIR:-/tmp}/cluster_wait.XXXXXX") || exit 70
CW_OUT=$CW_TMP/out; CW_ERR=$CW_TMP/err; CW_MSF=$CW_TMP/ms; CW_AN=$CW_TMP/an
trap 'rm -rf "$CW_TMP"' EXIT
trap 'exit 143' TERM INT HUP

# ---- bookkeeping ------------------------------------------------------------------------------------------------------
start_ms=$(cw_now_ms); deadline_ms=$(( start_ms + MAXMS )); last_good_ms=$start_ms
poll_no=0; SSH_MS=(); auth_strikes=0; err_count=0; last_err=; unconf=(); nm_explicit=0; nm_prefix=0
W_PFX=$PREFIX; W_MK=("${MARKERS[@]}"); W_FMK=("${FMARKERS[@]}"); W_IDS=(); W_PREV=; W_FORCE=0; W_RECENT=0
for id in "${JOBS[@]}"; do KNOWN[$id]=1; done

ssh_median() {
  [ ${#SSH_MS[@]} -gt 0 ] || { printf 'n/a'; return; }
  printf '%s\n' "${SSH_MS[@]}" | sort -n | awk '{ a[NR] = $1 } END { m = (NR % 2) ? a[(NR + 1) / 2] : (a[NR / 2] + a[NR / 2 + 1]) / 2; printf "%.2f s/call", m / 1000 }'
}

watching_line() {
  local s=
  [ ${#JOBS[@]} -gt 0 ] && s+="jobs $(IFS=,; echo "${JOBS[*]}")"
  [ -n "$PREFIX" ] && s+="${s:+ | }prefix $PREFIX"
  [ ${#MARKERS[@]} -gt 0 ] && s+="${s:+ | }marker ${MARKERS[*]}"
  [ ${#FMARKERS[@]} -gt 0 ] && s+="${s:+ | }fail-marker ${FMARKERS[*]}"
  printf 'watching: %s%s' "$s" "$([ "$IGNORE" = 1 ] && echo ' (failures ignored)')"
}

build_watch() {
  local b; W_IDS=(); W_PREV=
  for b in $(printf '%s\n' "${!KNOWN[@]}" | sort -n); do
    [ "${K_DONE[$b]:-0}" = 1 ] && continue
    W_IDS+=("$b")
    [ -n "${K_ARR[$b]:-}" ] && W_PREV+="$b:${K_PREVCNT[$b]:--} "
  done
  W_RECENT=0
  [ -n "$PREFIX" ] && [ ${#K_FROMPFX[@]} -eq 0 ] && [ "$poll_no" -le 3 ] && W_RECENT=$RECENT
  W_FORCE=0; [ $(( poll_no % CW_HEARTBEAT )) -eq 0 ] && W_FORCE=1
}

write_state() {  # write_state STATUS_TEXT
  [ -n "$STATEFILE" ] || return 0
  cw_summary
  local tmp="$STATEFILE.tmp.$$"
  { printf 'status: %s\nupdated: %s\n' "$1" "$(cw_clock)"; printf '%s\n' "${S_JOBS[@]:-}" "counts: $S_COUNTS" "failed: $S_FAILED"; } >"$tmp" 2>/dev/null \
    && mv -f "$tmp" "$STATEFILE" 2>/dev/null
}

# print the lines (at most 12), write the final state, exit
finish() {  # finish CODE REASON [EXTRA_LINE ...]
  local code=$1 reason=$2; shift 2
  local now_ms elapsed lines=() l n=0 i removed
  now_ms=$(cw_now_ms); elapsed=$(( now_ms - start_ms ))
  ETA_OUT=()
  # the ETA needs one more call (sacct for every watched id); never when the cluster is the problem (exit 3)
  if [ "$code" = 4 ] || { [ "$WANT_ETA" = 1 ] && [ "$code" = 2 ]; }; then eta_lines; fi
  cw_summary
  lines+=("cluster_wait: exit $code - $reason")
  lines+=("now $(cw_clock); waited $(cw_fmt_ms "$elapsed") of ${MAXMIN} min; ${NOTE}polls $poll_no; ssh $(ssh_median)")
  for l in "$@"; do lines+=("$l"); done
  lines+=("$(watching_line)")
  for l in "${S_JOBS[@]:-}"; do [ -n "$l" ] || continue; n=$(( n + 1 )); [ "$n" -le 3 ] && lines+=("$l"); done
  [ "$n" -gt 3 ] && lines+=("... and $(( n - 3 )) more job ids (the counts cover all)")
  lines+=("counts: $S_COUNTS")
  lines+=("failed: $S_FAILED")
  for l in "${ETA_OUT[@]:-}"; do [ -n "$l" ] && lines+=("$l"); done
  # never more than 12 lines: drop the watch line first, then job lines from the end
  while [ ${#lines[@]} -gt 12 ]; do
    removed=0
    for i in "${!lines[@]}"; do case ${lines[$i]} in watching:*) unset "lines[$i]"; lines=("${lines[@]}"); removed=1; break ;; esac; done
    if [ "$removed" = 0 ]; then
      for (( i = ${#lines[@]} - 1; i >= 2; i-- )); do case ${lines[$i]} in [0-9]*) unset "lines[$i]"; lines=("${lines[@]}"); removed=1; break ;; esac; done
    fi
    [ "$removed" = 1 ] || { lines=("${lines[@]:0:12}"); break; }
  done
  printf '%s\n' "${lines[@]}" | cut -c1-230
  write_state "finished, exit $code ($reason)"
  exit "$code"
}

# one more poll that asks sacct about every watched id, then the ETA report (fills ETA_OUT)
eta_lines() {
  ETA_OUT=()
  W_IDS=("${!KNOWN[@]}"); W_PREV=; W_FORCE=1; W_RECENT=0
  cw_poll
  [ "$P_STATUS" = ok ] || { ETA_OUT=("eta: not available (the cluster did not answer: $P_ERR)"); return 0; }
  cw_analyze eta >"$CW_AN"
  cw_ingest "$CW_AN"
  cw_eta_report "$CHAIN" "$CW_AN" "${JOBS[@]}"
  local l n=0
  for l in "${ETA_LINES[@]:-}"; do n=$(( n + 1 )); [ "$n" -le 3 ] && ETA_OUT+=("eta $l"); done
  [ "$n" -gt 3 ] && ETA_OUT+=("eta ... and $(( n - 3 )) more")
  ETA_OUT+=("eta $ETA_METHOD")
}

# ---- the wait loop ----------------------------------------------------------------------------------------------------
while :; do
  poll_no=$(( poll_no + 1 ))
  build_watch
  cw_poll
  SSH_MS+=("$CW_MS")
  now_ms=$(cw_now_ms)
  nap_ms=$INTERVAL_MS; jit=$(( INTERVAL_MS / 10 ))
  [ "$jit" -gt 0 ] && nap_ms=$(( INTERVAL_MS - jit + RANDOM % (2 * jit + 1) ))

  if [ "$P_STATUS" != ok ]; then
    # --- the cluster did not answer: never a reason to call a job finished
    err_count=$(( err_count + 1 )); last_err=$P_ERR
    if [ "$P_ERRCLASS" = auth ]; then auth_strikes=$(( auth_strikes + 1 )); nap_ms=$RECHECK_MS; else auth_strikes=0; fi
    if [ "$auth_strikes" -ge 2 ]; then
      finish 3 "NEEDS THE OWNER: the shared ssh connection to bouchet is gone ($P_ERR)" \
        "the jobs keep running; no retry loop (a new Duo login of the owner is needed), then run the SAME command again"
    fi
    bad_ms=$(( now_ms - last_good_ms ))
    if [ "$bad_ms" -ge "$DOWN_MS" ]; then
      finish 3 "NEEDS THE OWNER: the cluster did not answer for $(cw_fmt_ms "$bad_ms") ($err_count failed polls; last: $P_ERR)" \
        "last good poll $(cw_clock $(( (last_good_ms + 500) / 1000 ))); the jobs keep running; do not loop on ssh; report this, then run the SAME command again"
    fi
    write_state "waiting, poll $poll_no failed ($P_ERR)"
  else
    auth_strikes=0
    cw_analyze poll >"$CW_AN"
    cw_ingest "$CW_AN"
    # --- classify every watched id
    unconf=(); allfinal=1; nwatch=0; nm_now=0; nm_ids=
    for b in "${!KNOWN[@]}"; do
      nwatch=$(( nwatch + 1 )); st=${K_STATUS[$b]:-UNKNOWN}
      case $st in
        FINAL) K_DONE[$b]=1 ;;
        ACTIVE)
          # a job whose every queued task waits on a dependency that can never be satisfied is dead (counted as a failure)
          if [ "${K_DEPN[$b]:-0}" -gt 0 ] && [ "${K_DEPN[$b]:-0}" -ge $(( ${K_QRUN[$b]:-0} + ${K_QPEND[$b]:-0} )) ]; then :; else allfinal=0; fi ;;
        WAIT) allfinal=0; unconf+=("$b") ;;
        *) allfinal=0
           if [ -z "${K_SEEN[$b]:-}" ] && [ "$SQOK" = 1 ] && [ "${K_RAN[$b]:-0}" = 1 ]; then nm_now=$(( nm_now + 1 )); nm_ids+="$b "
           else unconf+=("$b"); fi ;;
      esac
    done
    if [ "$nm_now" -gt 0 ]; then nm_explicit=$(( nm_explicit + 1 )); else nm_explicit=0; fi
    if [ -n "$PREFIX" ] && [ ${#JOBS[@]} -eq 0 ] && [ ${#MARKERS[@]} -eq 0 ] && [ ${#FMARKERS[@]} -eq 0 ] && [ ${#K_FROMPFX[@]} -eq 0 ] && [ "$SQOK" = 1 ] && { [ "$W_RECENT" -eq 0 ] || [ "$RRC" = 0 ]; }; then
      nm_prefix=$(( nm_prefix + 1 )); else nm_prefix=0; fi
    if [ "$SQOK" = 1 ] && [ ${#unconf[@]} -eq 0 ]; then last_good_ms=$now_ms; fi

    # --- markers (cheap, answered by the same call)
    fm_hit=; mk_hit=
    for p in "${!FM_STATE[@]}"; do [ "${FM_STATE[$p]}" = 1 ] && fm_hit=$p; done
    for p in "${!MK_STATE[@]}"; do [ "${MK_STATE[$p]}" = 1 ] && mk_hit=$p; done
    cw_summary
    if [ -n "$fm_hit" ]; then finish 2 "fail marker exists: $fm_hit"; fi
    if [ -n "$mk_hit" ]; then finish 0 "marker exists: $mk_hit"; fi
    if [ "$S_NFAIL" -gt 0 ] && [ "$IGNORE" = 0 ]; then
      active=0
      for b in "${!KNOWN[@]}"; do
        [ "${K_STATUS[$b]:-}" = ACTIVE ] || continue
        n=$(( ${K_QRUN[$b]:-0} + ${K_QPEND[$b]:-0} ))
        [ "${K_DEPN[$b]:-0}" -ge "$n" ] && continue   # dead: every queued task waits on a dependency that can never be satisfied
        active=$(( active + n ))
      done
      if [ "$active" -gt 0 ]; then finish 2 "$S_NFAIL failure(s) seen, $active task(s) still queued or running (--ignore-fail waits for them)"
      else finish 2 "$S_NFAIL failure(s); every other watched job has ended"; fi
    fi
    if [ "$nwatch" -gt 0 ] && [ "$allfinal" = 1 ]; then
      if [ "$S_NFAIL" -gt 0 ]; then finish 0 "all $nwatch watched job id(s) have left the queue; $S_NFAIL failure(s) ignored (--ignore-fail)"
      else finish 0 "all $nwatch watched job id(s) have left the queue, no failure state"; fi
    fi
    if [ "$nm_explicit" -ge 2 ]; then finish 5 "nothing matched: no queue entry and no sacct record for job id(s) ${nm_ids% }" "check the id(s); sacct only knows jobs of this account"; fi
    if [ "$nm_prefix" -ge 2 ]; then finish 5 "nothing matched: no job of yours with prefix '$PREFIX' is queued or ended in the last ${RECENT} min" "check the prefix, or widen it with --recent-minutes"; fi
    # --- not finished: how long may it stay unclear?
    bad_ms=$(( now_ms - last_good_ms ))
    if [ "$bad_ms" -ge "$DOWN_MS" ]; then
      if [ "$SQOK" != 1 ]; then why="squeue keeps failing (${SQERR:-no message})"; else why="squeue and sacct disagree about ${unconf[*]}: the jobs are NOT treated as finished"; fi
      finish 3 "NEEDS THE OWNER: the scheduler did not answer consistently for $(cw_fmt_ms "$bad_ms")" "$why" "the jobs keep running as far as known; do not resubmit; check by hand, then run the SAME command again"
    fi
    if [ "$nm_now" -gt 0 ] || [ "${#unconf[@]}" -gt 0 ] || [ "$SQOK" != 1 ]; then nap_ms=$RECHECK_MS; fi
    write_state "waiting, poll $poll_no$([ ${#unconf[@]} -gt 0 ] && echo ", unconfirmed: ${unconf[*]}")"
  fi

  # --- budget
  now_ms=$(cw_now_ms)
  if [ "$now_ms" -ge "$deadline_ms" ]; then
    finish 4 "time budget of ${MAXMIN} min used up; nothing wrong: run the SAME command again now"
  fi
  rem_ms=$(( deadline_ms - now_ms )); [ "$nap_ms" -gt "$rem_ms" ] && nap_ms=$rem_ms; [ "$nap_ms" -lt 50 ] && nap_ms=50
  sleep "$(awk -v m="$nap_ms" 'BEGIN { printf "%.3f", m / 1000 }')"
done
