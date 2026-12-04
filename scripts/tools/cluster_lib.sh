#!/bin/bash
# cluster_lib.sh - shared helpers of cluster_wait.sh and cluster_eta.sh. Source it, do not run it. Docs: docs/CLUSTER_WAIT.md
#
# Design rules (owner's, 2026-12-04):
#  * Every cluster contact is ONE short ssh call (cw_ssh): jitter, then a flock lock file shared by all users of the
#    scripts on this machine (so the single shared control connection never sees two sessions at once), then
#    `timeout` around the ssh itself. The ssh form is the only one that works: ssh -o BatchMode=yes -o ControlMaster=no
#    -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet '<cmds>'.
#  * The remote side runs squeue, sacct and `test -e` only: job STATES, ids, names, exit codes, elapsed times. It never
#    reads a job's output, score or log (some runs are sealed). No python on the login node (awk / sed / grep only).
#  * One bad poll must never be read as "all jobs gone": a watched job counts as finished only when sacct (asked in the
#    same call) reports a TERMINAL state for it; an empty or failing squeue alone never ends a wait.
#  * Portable awk only (local awk is mawk, the login node has gawk).

CW_HOST=${CW_HOST:-bouchet}
CW_LOCK=${CW_LOCK:-/tmp/cluster_wait_ssh.lock}      # shared by every cluster_wait / cluster_eta on this machine
CW_LOCK_WAIT=${CW_LOCK_WAIT:-120}                   # seconds to wait for the lock before the poll counts as failed
CW_SSH_TIMEOUT=${CW_SSH_TIMEOUT:-30}                # seconds, the ssh call itself
CW_JITTER_MS=${CW_JITTER_MS:-1500}                  # random pause (0..N ms) before taking the lock
CW_HEARTBEAT=${CW_HEARTBEAT:-8}                     # every N-th poll also asks sacct about every watched array
CW_CLUSTER_TZ=${CW_CLUSTER_TZ:-America/New_York}    # the cluster clock (EST); this machine is CST

# ---------------------------------------------------------------------------------------------------------------------
# small helpers

cw_now_ms() { local n; n=$(date +%s%N); echo $(( n / 1000000 )); }

# "2026-12-04 13:25:11 EST / 12:25:11 CST" for an epoch (default: now): cluster zone first, then this machine's zone
cw_clock() {
  local e=${1:-$(date +%s)}
  printf '%s / %s' "$(TZ=$CW_CLUSTER_TZ date -d "@$e" '+%Y-%m-%d %H:%M:%S %Z')" "$(date -d "@$e" '+%H:%M:%S %Z')"
}

# elapsed milliseconds -> 45s / 12m34s / 1h05m
cw_fmt_ms() {
  local s=$(( $1 / 1000 ))
  if [ "$s" -ge 3600 ]; then printf '%dh%02dm' $(( s / 3600 )) $(( (s % 3600) / 60 ))
  elif [ "$s" -ge 60 ]; then printf '%dm%02ds' $(( s / 60 )) $(( s % 60 ))
  else printf '%ds' "$s"; fi
}

# integer arithmetic on decimals, awk (no bc needed): cw_calc 'expr'. The expression is evaluated in an assignment because an
# unparenthesised ">" inside printf would be awk's output redirection.
cw_calc() { awk "BEGIN { x = ($1); printf \"%d\", x }"; }

# ---------------------------------------------------------------------------------------------------------------------
# awk code shared by the remote filter and the local analyzer (POSIX awk: no gawk extensions, no single quotes inside)

IFS= read -r -d '' CW_AWK_COMMON <<'CW_EOF'
function base(id,   p) {
  p = index(id, "_"); if (p == 0) p = index(id, "+")
  return (p > 0) ? substr(id, 1, p - 1) : id
}
function cnt(id,   k, s, n, parts, i, item, st, lo, hi, c) {
  k = index(id, "_[")
  if (k == 0) return 1
  s = substr(id, k + 2); sub(/\].*$/, "", s)
  k = index(s, "%"); if (k > 0) s = substr(s, 1, k - 1)
  c = 0; n = split(s, parts, ",")
  for (i = 1; i <= n; i++) {
    item = parts[i]; st = 1
    k = index(item, ":"); if (k > 0) { st = substr(item, k + 1) + 0; item = substr(item, 1, k - 1); if (st < 1) st = 1 }
    k = index(item, "-")
    if (k > 0) { lo = substr(item, 1, k - 1) + 0; hi = substr(item, k + 1) + 0; if (hi >= lo) c += int((hi - lo) / st) + 1 }
    else c += 1
  }
  return (c > 0) ? c : 1
}
function thr(id,   k, s) {
  k = index(id, "%"); if (k == 0) return 0
  s = substr(id, k + 1); sub(/\].*$/, "", s)
  return s + 0
}
CW_EOF

# Remote filter: reads the squeue lines (id|name|state|reason|time|limit), keeps the watched ones and prints
#   Q|<line>   for every watched job / array task / collapsed pending range
#   NEED|ids   the watched ids sacct must be asked about in this very call: ids that are absent from the queue (finished,
#              or a scheduler hiccup that has to be confirmed), arrays whose unfinished-task count changed since the
#              previous poll (a task ended: failure check), and every watched array on a heartbeat poll.
IFS= read -r -d '' CW_AWK_REMOTE <<'CW_EOF'
BEGIN {
  n = split(ids, a, " "); for (i = 1; i <= n; i++) want[a[i]] = 1
  n = split(prev, a, " "); for (i = 1; i <= n; i++) { k = index(a[i], ":"); if (k > 1) pv[substr(a[i], 1, k - 1)] = substr(a[i], k + 1) }
}
NF >= 6 && $1 ~ /^[0-9]+/ {
  b = base($1)
  if (!(b in want) && !(pfx != "" && index($2, pfx) == 1)) next
  print "Q|" $0
  seen[b] = 1; c[b] += cnt($1)
  if (index($1, "_") > 0) arr[b] = 1
}
END {
  need = ""
  for (b in want) if (!(b in seen)) need = need " " b
  for (b in seen) {
    if (arr[b]) { if (force + 0 > 0 || !(b in pv) || pv[b] != c[b]) need = need " " b }
    else if (force + 0 > 0 && (b in want)) need = need " " b
  }
  print "NEED|" substr(need, 2)
}
CW_EOF

# The remote command (POSIX sh, run by the login shell). @AWK@ is replaced by common + remote awk code.
IFS= read -r -d '' CW_REMOTE_BODY <<'CW_EOF'
F='JobID,JobName,State,ExitCode,Elapsed,End'
U=${USER:-$(id -un)}
echo "T|$(date +%s)|$(date '+%F %T %Z')"
for p in $MK; do if test -e "$p"; then echo "MK|1|$p"; else echo "MK|0|$p"; fi; done
for p in $FMK; do if test -e "$p"; then echo "FM|1|$p"; else echo "FM|0|$p"; fi; done
SQ=$(squeue -h -u "$U" -o '%i|%j|%T|%r|%M|%l' 2>&1); RC=$?
echo "SQRC|$RC"
NEED=
if [ "$RC" -eq 0 ]; then
  OUT=$(printf '%s\n' "$SQ" | awk -F'|' -v ids="$IDS" -v pfx="$PFX" -v prev="$PREV" -v force="$FORCE" '@AWK@')
  printf '%s\n' "$OUT" | grep '^Q|'
  NEED=$(printf '%s\n' "$OUT" | sed -n 's/^NEED|//p')
else
  echo "SQERR|$(printf '%s\n' "$SQ" | head -n 1 | cut -c1-160)"
  NEED=$IDS
fi
echo "SAIDS|$NEED"
if [ -n "$NEED" ]; then
  SA=$(sacct -n -P -X -j "$(printf '%s' "$NEED" | tr ' ' ',')" -o "$F" 2>&1); RC=$?
  echo "SARC|$RC"
  if [ "$RC" -eq 0 ]; then printf '%s\n' "$SA" | grep '|' | sed 's/^/S|/'; else echo "SAERR|$(printf '%s\n' "$SA" | head -n 1 | cut -c1-160)"; fi
fi
if [ "$RECENT" -gt 0 ] 2>/dev/null && [ -n "$PFX" ]; then
  RS=$(sacct -n -P -X -u "$U" -S "now-${RECENT}minutes" -o "$F" 2>&1); RC=$?
  echo "RRC|$RC"
  if [ "$RC" -eq 0 ]; then printf '%s\n' "$RS" | awk -F'|' -v pfx="$PFX" 'index($2, pfx) == 1' | sed 's/^/R|/'; fi
fi
echo END
CW_EOF
CW_REMOTE_BODY=${CW_REMOTE_BODY//@AWK@/$CW_AWK_COMMON$'\n'$CW_AWK_REMOTE}

# Local analyzer. Input: the poll answer (Q|, S|, R| lines; other lines are ignored).
# -v sqok=1|0 (squeue answered)  sarc=<rc of the sacct call, -1 if not run>  rrc=<rc of the recent lookup, -1>
#    saids=" id id " (ids sacct was asked about)  ids=" id id " (watched ids)  mode=poll|eta
# Output, one line per watched base id (array job or plain job):
#   J|id|name|isarray|qrun|qpend|throttle|pend_reasons|dep_never|dep_id|sacct_n|sacct_active|terminal_counts|nfail|fail_list|ran|status
#   status: ACTIVE  listed by squeue
#           FINAL   gone from squeue and sacct reports only terminal states (the ONLY way a job counts as finished)
#           WAIT    gone from squeue but sacct still reports an active state (hiccup, or end-of-job lag)
#           UNKNOWN no usable answer (sacct empty or failed)
#   mode=eta adds:  ETA|id|name|kind|remaining_s|bound_s|text   (kind: done|failed|est|none)
IFS= read -r -d '' CW_AWK_ANALYZE <<'CW_EOF'
function secs(t,   d, p, n, a, s) {
  if (t == "" || t == "UNLIMITED" || t == "INVALID" || t == "NOT_SET" || t == "Partition_Limit") return -1
  d = 0; p = index(t, "-")
  if (p > 0) { d = substr(t, 1, p - 1) + 0; t = substr(t, p + 1) }
  n = split(t, a, ":")
  if (n == 3) s = a[1] * 3600 + a[2] * 60 + a[3]
  else if (n == 2) s = a[1] * 60 + a[2]
  else s = a[1] + 0
  return d * 86400 + s
}
function norm(st,   p) { p = index(st, " "); return (p > 0) ? substr(st, 1, p - 1) : st }
function addbase(b) { if (!(b in isb)) { isb[b] = 1; nb++; ord[nb] = b } }
function fmtdur(s) {
  if (s < 90) return sprintf("%d s", s + 0.5)
  if (s < 600) return sprintf("%.1f min", s / 60)
  if (s < 5400) return sprintf("%d min", s / 60 + 0.5)
  return sprintf("%d h %02d min", s / 3600, (s % 3600) / 60)
}
function median(v, n,   gap, i, j, t) {
  for (gap = int(n / 2); gap > 0; gap = int(gap / 2))
    for (i = gap + 1; i <= n; i++) { t = v[i]; for (j = i; j > gap && v[j - gap] > t; j -= gap) v[j] = v[j - gap]; v[j] = t }
  return (n % 2) ? v[(n + 1) / 2] : (v[n / 2] + v[n / 2 + 1]) / 2
}
BEGIN {
  FS = "|"
  n = split("PENDING RUNNING SUSPENDED COMPLETING CONFIGURING REQUEUED RESIZING SIGNALING STAGE_OUT STOPPED REQUEUE_HOLD REQUEUE_FED RESV_DEL_HOLD SPECIAL_EXIT", t, " ")
  for (i = 1; i <= n; i++) ACT[t[i]] = 1
  n = split("PENDING REQUEUED REQUEUE_HOLD REQUEUE_FED RESV_DEL_HOLD SPECIAL_EXIT", t, " ")
  for (i = 1; i <= n; i++) PND[t[i]] = 1
  n = split("FAILED TIMEOUT NODE_FAIL OUT_OF_MEMORY CANCELLED BOOT_FAIL DEADLINE PREEMPTED REVOKED", t, " ")
  for (i = 1; i <= n; i++) FAIL[t[i]] = 1
  n = split(ids, t, " "); for (i = 1; i <= n; i++) addbase(t[i])
  n = split(saids, t, " "); for (i = 1; i <= n; i++) inSA[t[i]] = 1
}
$1 == "Q" {
  id = $2; b = base(id); addbase(b)
  name[b] = $3
  k = cnt(id)
  if (index(id, "_") > 0) arr[b] = 1
  st = $4; rs = $5
  qn[b] += k
  if (st in PND) {
    qpend[b] += k
    if (!((b, rs) in qr)) { nrl[b]++; rl[b, nrl[b]] = rs }
    qr[b, rs] += k
    if (index(id, "%") > 0) thrv[b] = thr(id)
  } else {
    qrun[b] += k
    nrun[b]++; rel[b, nrun[b]] = secs($6)
  }
  if (rs == "DependencyNeverSatisfied") { depn[b] += k; depid[b] = id }
  lm = secs($7); if (lm > lim[b]) lim[b] = lm
}
$1 == "S" || $1 == "R" {
  id = $2; b = base(id); addbase(b)
  if ($1 == "R") isR[b] = 1
  if (name[b] == "") name[b] = $3
  k = cnt(id)
  if (index(id, "_") > 0) arr[b] = 1
  st = norm($4); ex = $5
  sn[b] += k
  if (st == "COMPLETED" || (st in FAIL)) {
    sterm[b] += k
    if (!((b, st) in sc)) { nsl[b]++; sl[b, nsl[b]] = st }
    sc[b, st] += k
    if (st == "COMPLETED") { ndone[b]++; dEl[b, ndone[b]] = secs($6) }
    else { sfn[b] += k; if (nf[b] < 5) { nf[b]++; sfl[b] = sfl[b] id " " st " " ex ";" } }
  } else sact[b] += k
}
END {
  for (bi = 1; bi <= nb; bi++) {
    b = ord[bi]
    ran = ((sarc == 0 && (b in inSA)) || (isR[b] && rrc == 0)) ? 1 : 0
    if (qn[b] > 0) status = "ACTIVE"
    else if (ran && sn[b] > 0 && sact[b] == 0) status = "FINAL"
    else if (ran && sn[b] > 0) status = "WAIT"
    else status = "UNKNOWN"
    reas = ""; for (i = 1; i <= nrl[b]; i++) { sep = (i > 1) ? "," : ""; reas = reas sep rl[b, i] ":" qr[b, rl[b, i]] }
    tc = ""; for (i = 1; i <= nsl[b]; i++) { sep = (i > 1) ? "," : ""; tc = tc sep sl[b, i] "=" sc[b, sl[b, i]] }
    printf "J|%s|%s|%d|%d|%d|%d|%s|%d|%s|%d|%d|%s|%d|%s|%d|%s\n", b, name[b], arr[b] + 0, qrun[b] + 0, qpend[b] + 0, thrv[b] + 0, reas, depn[b] + 0, depid[b], sn[b] + 0, sact[b] + 0, tc, sfn[b] + 0, sfl[b], ran, status
    if (mode != "eta") continue
    # ---- throughput ETA for this id --------------------------------------------------------------------------------
    nD = ndone[b] + 0; R = qrun[b] + 0; P = qpend[b] + 0; F = sfn[b] + 0; T = sterm[b] + 0; M = T + R + P
    kind = "none"; rem = 0; bound = -1; text = ""
    lbl = b " " name[b]
    if (status == "FINAL") {
      if (F > 0) { kind = "failed"; text = sprintf("%s: ended, %d of %d %s not COMPLETED (%s)", lbl, F, M, arr[b] ? "tasks" : "job", tc) }
      else { kind = "done"; text = sprintf("%s: finished (%s)", lbl, tc) }
    } else if (status != "ACTIVE") {
      text = sprintf("%s: no estimate (the cluster did not give a clear state: %s)", lbl, status)
    } else if (!arr[b]) {
      el = (nrun[b] > 0) ? rel[b, 1] : 0
      if (R > 0) {
        text = sprintf("%s: no estimate yet (single job, nothing finished; running %s", lbl, fmtdur(el))
        if (lim[b] > 0) { bound = lim[b] - el; if (bound < 0) bound = 0; text = text sprintf(" of its %s limit: at most %s left)", fmtdur(lim[b]), fmtdur(bound)) } else text = text ")"
      } else text = sprintf("%s: no estimate yet (waiting in the queue%s)", lbl, nrl[b] > 0 ? ", reason " rl[b, 1] : "")
    } else if (nD == 0) {
      text = sprintf("%s: no estimate yet (no task has finished; %d running, %d pending)", lbl, R, P)
      if (R > 0 && P == 0 && lim[b] > 0) { bound = 0; for (i = 1; i <= nrun[b]; i++) { v = lim[b] - rel[b, i]; if (v > bound) bound = v }; text = sprintf("%s: no estimate yet (no task has finished; %d running, none pending; time limit: at most %s left)", lbl, R, fmtdur(bound)) }
    } else {
      for (i = 1; i <= nD; i++) dv[i] = dEl[b, i]
      tm = median(dv, nD)
      fl = (F > 0) ? sprintf(", %d failed", F) : ""
      if (R == 0) {
        text = sprintf("%s: no estimate (%d of %d tasks done%s, median task time %s, but no task is running now; %d pending%s)", lbl, nD, M, fl, fmtdur(tm), P, nrl[b] > 0 ? ", reason " rl[b, 1] : "")
      } else if (tm <= 0) {
        text = sprintf("%s: no estimate (median task time of the %d finished tasks is 0 s)", lbl, nD)
      } else {
        for (i = 1; i <= R; i++) { x = tm - rel[b, i]; sl_[i] = (x > 0) ? x : 0 }
        if (P * R > 2000000) { tot = 0; for (i = 1; i <= R; i++) tot += sl_[i]; rem = (tot + P * tm) / R }
        else {
          for (j = 1; j <= P; j++) { mi = 1; for (i = 2; i <= R; i++) if (sl_[i] < sl_[mi]) mi = i; sl_[mi] += tm }
          rem = 0; for (i = 1; i <= R; i++) if (sl_[i] > rem) rem = sl_[i]
        }
        if (rem < 1) {
          lo = 0; for (i = 1; i <= R; i++) if (rel[b, i] > lo) lo = rel[b, i]
          text = sprintf("%s: no estimate (%d of %d tasks done%s, median task time %s; all %d running tasks already ran longer than that, longest %s)", lbl, nD, M, fl, fmtdur(tm), R, fmtdur(lo))
        } else {
          kind = "est"
          th = (thrv[b] > 0) ? sprintf(", throttle %d", thrv[b]) : ""
          text = sprintf("%s: %d of %d tasks done%s, median task time %s, about %s left at the current concurrency (%d running, %d pending%s)", lbl, nD, M, fl, fmtdur(tm), fmtdur(rem), R, P, th)
        }
      }
    }
    printf "ETA|%s|%s|%s|%d|%d|%s\n", b, name[b], kind, rem + 0.5, bound, text
  }
}
CW_EOF

# ---------------------------------------------------------------------------------------------------------------------
# ssh: one short call, jittered, serialised with flock, wrapped in timeout. Sets CW_RC (0 = ok, 124 = timeout,
# 98 = lock busy, else ssh's own code), CW_MS (duration of the ssh call itself), and leaves stdout / stderr in
# $CW_OUT / $CW_ERR (the caller sets CW_TMP to a private directory).

cw_ssh() {
  local cmd=$1 jit
  : >"$CW_OUT"; : >"$CW_ERR"; echo 0 >"$CW_MSF"
  if [ "${CW_JITTER_MS:-0}" -gt 0 ] 2>/dev/null; then
    jit=$(( (RANDOM * 32768 + RANDOM) % (CW_JITTER_MS + 1) ))
    sleep "$(awk -v m="$jit" 'BEGIN { printf "%.3f", m / 1000 }')"
  fi
  if ! : >>"$CW_LOCK" 2>/dev/null; then CW_RC=97; CW_MS=0; return 0; fi
  (
    flock -w "$CW_LOCK_WAIT" 9 || exit 98
    t0=$(date +%s%N)
    timeout -k 3 "$CW_SSH_TIMEOUT" ssh -o BatchMode=yes -o ControlMaster=no -o 'ControlPath=~/.ssh/cm/%r@%h:%p' "$CW_HOST" "$cmd" </dev/null >"$CW_OUT" 2>"$CW_ERR" 9>&-
    rc=$?
    echo $(( ($(date +%s%N) - t0) / 1000000 )) >"$CW_MSF"
    exit "$rc"
  ) 9>>"$CW_LOCK"
  CW_RC=$?
  CW_MS=$(cat "$CW_MSF" 2>/dev/null); CW_MS=${CW_MS:-0}
}

# Build the remote command from the W_* globals:
#   W_IDS (array of watched ids)  W_PFX  W_MK / W_FMK (arrays of remote paths)  W_PREV  W_FORCE (0|1)  W_RECENT (minutes, 0 = off)
cw_remote_script() {
  local IFS=' '
  printf "IDS='%s'; PFX='%s'; MK='%s'; FMK='%s'; PREV='%s'; FORCE=%s; RECENT=%s\n" \
    "${W_IDS[*]:-}" "${W_PFX:-}" "${W_MK[*]:-}" "${W_FMK[*]:-}" "${W_PREV:-}" "${W_FORCE:-0}" "${W_RECENT:-0}"
  printf '%s\n' "$CW_REMOTE_BODY"
}

# One poll = one ssh call. Sets:
#   P_STATUS  ok | fail      P_ERRCLASS  auth | timeout | refused | lock | truncated | other      P_ERR  short text (no job output)
#   SQOK (1 when squeue answered with rc 0)  SARC  RRC  SAIDS  R_EPOCH (cluster clock)  MK_STATE[path]  FM_STATE[path]
declare -A MK_STATE=() FM_STATE=()
cw_poll() {
  local tag a b c e1 eall
  P_STATUS=ok; P_ERRCLASS=; P_ERR=; SQOK=0; SARC=-1; RRC=-1; SAIDS=; R_EPOCH=0; SQERR=; SAERR=
  MK_STATE=(); FM_STATE=()
  cw_ssh "$(cw_remote_script)"
  # ssh's own error text (not job output): classify from the first lines, show the last one
  eall=$(head -n 8 "$CW_ERR" 2>/dev/null | tr -cd '[:print:]\n')
  e1=$(printf '%s\n' "$eall" | grep -v '^$' | tail -n 1 | cut -c1-110)
  if [ "$CW_RC" -ne 0 ]; then
    P_STATUS=fail; P_ERR=${e1:-"ssh exit code $CW_RC"}
    case $CW_RC in
      124|137) P_ERRCLASS=timeout; P_ERR="ssh timed out after ${CW_SSH_TIMEOUT} s" ;;
      98) P_ERRCLASS=lock; P_ERR="ssh lock busy for ${CW_LOCK_WAIT} s" ;;
      97) P_ERRCLASS=lock; P_ERR="cannot open the lock file $CW_LOCK" ;;
      *) case $eall in
           *"Permission denied"*|*"Host key verification failed"*|*"Authentication failed"*|*"Too many authentication failures"*) P_ERRCLASS=auth ;;
           *"refused by peer"*|*"mux_client_request_session"*|*"Session open refused"*) P_ERRCLASS=refused ;;
           *) P_ERRCLASS=other ;;
         esac ;;
    esac
    return 0
  fi
  if [ "$(tail -n 1 "$CW_OUT" 2>/dev/null)" != END ]; then P_STATUS=fail; P_ERRCLASS=truncated; P_ERR="answer cut short"; return 0; fi
  while IFS='|' read -r tag a b c; do
    case $tag in
      T) R_EPOCH=$a ;;
      MK) MK_STATE[$b]=$a ;;
      FM) FM_STATE[$b]=$a ;;
      SQRC) [ "$a" = 0 ] && SQOK=1 ;;
      SQERR) SQERR=$a ;;
      SARC) SARC=$a ;;
      SAERR) SAERR=$a ;;
      SAIDS) SAIDS=$a ;;
      RRC) RRC=$a ;;
    esac
  done <"$CW_OUT"
  return 0
}

# Analyze the last poll (modes: poll, eta); prints J| (and ETA|) lines.
cw_analyze() {
  local IFS=' '
  awk -v sqok="$SQOK" -v sarc="$SARC" -v rrc="$RRC" -v saids=" $SAIDS " -v ids=" ${W_IDS[*]:-} " -v mode="${1:-poll}" \
    "$CW_AWK_COMMON"$'\n'"$CW_AWK_ANALYZE" "$CW_OUT"
}

# The remote script must stay a states-only reader. Used by the tests and callable by hand.
cw_remote_is_states_only() {
  local s; s=$( W_IDS=(1); W_PFX=x; W_MK=(); W_FMK=(); W_PREV=; W_FORCE=0; W_RECENT=1; cw_remote_script )
  ! printf '%s\n' "$s" | grep -E -q '(^|[^A-Za-z_])(cat|tail|less|more|zcat|strings|od|xxd|sstat|scontrol|sattach|find|rm|mv|cp|tee|sbatch|scancel)([^A-Za-z_]|$)'
}

# ---------------------------------------------------------------------------------------------------------------------
# validation: the values are pasted into the remote command, so only safe characters are accepted

cw_is_num()    { [[ ${1:-} =~ ^[0-9]+(\.[0-9]+)?$ ]]; }
cw_is_id()     { [[ ${1:-} =~ ^[0-9]+$ ]]; }
cw_is_prefix() { [[ ${1:-} =~ ^[A-Za-z0-9_.-]+$ ]]; }
cw_is_path()   { [[ ${1:-} =~ ^/[A-Za-z0-9_./+=:@%,-]+$ ]]; }

# ---------------------------------------------------------------------------------------------------------------------
# watch state, one entry per base job id (array job or plain job)

declare -A KNOWN=() EXPL=() K_NAME=() K_ARR=() K_QRUN=() K_QPEND=() K_THR=() K_REAS=() K_DEPN=() K_DEPID=() \
           K_SN=() K_SACT=() K_STERM=() K_SFN=() K_SFL=() K_STATUS=() K_RAN=() K_SEEN=() K_DONE=() K_FROMPFX=() K_PREVCNT=()
declare -A AGG=()

# Fold the analyzer output (file $1, J| lines) into the watch state.
cw_ingest() {
  local tag b name arr qrun qpend thrv reas depn depid sn sact sterm sfn sfl ran status
  while IFS='|' read -r tag b name arr qrun qpend thrv reas depn depid sn sact sterm sfn sfl ran status; do
    [ "$tag" = J ] || continue
    KNOWN[$b]=1
    [ -n "$name" ] && K_NAME[$b]=$name
    [ "$arr" = 1 ] && K_ARR[$b]=1
    [ -z "${EXPL[$b]:-}" ] && K_FROMPFX[$b]=1
    # The queue picture is replaced by every answer, except when a job that WAS seen is missing from the queue and nothing
    # confirms its end (status WAIT / UNKNOWN): then the last confirmed picture is kept instead of an untrusted empty one.
    if [ "$SQOK" = 1 ] && { [ -z "${K_SEEN[$b]:-}" ] || { [ "$status" != WAIT ] && [ "$status" != UNKNOWN ]; }; }; then
      K_QRUN[$b]=$qrun; K_QPEND[$b]=$qpend; K_THR[$b]=$thrv; K_REAS[$b]=$reas; K_DEPN[$b]=$depn; K_DEPID[$b]=$depid
    fi
    if [ "$ran" = 1 ] && [ "$sn" -gt 0 ]; then
      K_SN[$b]=$sn; K_SACT[$b]=$sact; K_STERM[$b]=$sterm; K_SFN[$b]=$sfn; K_SFL[$b]=$sfl
    fi
    # The array count that the next poll compares against advances only when sacct was consulted in this poll AND agrees
    # with squeue on how many tasks are unfinished. A failed sacct call, or accounting that lags (a task that just ended
    # still shown RUNNING), therefore makes the next poll ask sacct again: no task end can slip through unseen.
    if [ "$ran" = 1 ] && [ "$SQOK" = 1 ] && [ "$arr" = 1 ] && [ "$sact" = $(( qrun + qpend )) ]; then K_PREVCNT[$b]=$(( qrun + qpend )); fi
    K_STATUS[$b]=$status; K_RAN[$b]=$ran
    case $status in ACTIVE|FINAL|WAIT) K_SEEN[$b]=1 ;; esac
  done <"$1"
}

# Summary of what is known, from the watch state. Sets S_JOBS (one line per job), S_COUNTS, S_FAILED (text), S_NFAIL.
cw_summary() {
  local b q p reas kv st n ex line kind total f id fst fex failed_items=() parts kvs fl first
  AGG=(); S_JOBS=(); S_FAILED=; S_NFAIL=0
  for b in $(printf '%s\n' "${!KNOWN[@]}" | sort -n); do
    q=${K_QRUN[$b]:-0}; p=${K_QPEND[$b]:-0}; parts=(); total=$(( q + p ))
    if [ "$q" -gt 0 ]; then parts+=("RUNNING $q"); AGG[RUNNING]=$(( ${AGG[RUNNING]:-0} + q )); fi
    if [ "$p" -gt 0 ]; then
      reas=${K_REAS[$b]:-}; reas=${reas%%,*}; reas=${reas%%:*}
      parts+=("PENDING $p${reas:+ ($reas)}"); AGG[PENDING]=$(( ${AGG[PENDING]:-0} + p ))
    fi
    IFS=, read -ra kvs <<<"${K_STERM[$b]:-}"
    for kv in "${kvs[@]:-}"; do
      [ -n "$kv" ] || continue
      st=${kv%%=*}; n=${kv#*=}; total=$(( total + n )); AGG[$st]=$(( ${AGG[$st]:-0} + n ))
      if [ -z "${K_ARR[$b]:-}" ] && [ "$st" != COMPLETED ]; then
        ex=; first=${K_SFL[$b]:-}; first=${first%%;*}; ex=${first##* }; parts+=("$st (exit $ex)")
      elif [ -z "${K_ARR[$b]:-}" ]; then parts+=("$st")
      else parts+=("$st $n"); fi
    done
    [ ${#parts[@]} -gt 0 ] || parts=("no answer about this id yet")
    kind=; [ -n "${K_ARR[$b]:-}" ] && kind=" [array${total:+, $total tasks}]"
    line="$b ${K_NAME[$b]:-?}$kind: $(IFS=,; printf '%s' "${parts[*]}" | sed 's/,/, /g')"
    S_JOBS+=("$line")
    # failures: finished records in a failure state (sacct) and dependencies that can never be satisfied (squeue)
    fl=${K_SFL[$b]:-}
    while [ -n "$fl" ]; do
      f=${fl%%;*}; fl=${fl#*;}; [ "$fl" = "$f" ] && fl=
      [ -n "$f" ] || continue
      id=${f%% *}; fst=${f#* }; fex=${fst#* }; fst=${fst%% *}
      failed_items+=("$id ${K_NAME[$b]:-?} $fst exit $fex")
    done
    if [ "${K_SFN[$b]:-0}" -gt 5 ]; then failed_items+=("(+$(( ${K_SFN[$b]} - 5 )) more failed tasks of $b)"); fi
    S_NFAIL=$(( S_NFAIL + ${K_SFN[$b]:-0} ))
    if [ "${K_DEPN[$b]:-0}" -gt 0 ]; then
      failed_items+=("${K_DEPID[$b]:-$b} ${K_NAME[$b]:-?} PENDING (DependencyNeverSatisfied)"); S_NFAIL=$(( S_NFAIL + K_DEPN[$b] ))
    fi
  done
  S_COUNTS=
  for st in RUNNING PENDING COMPLETED; do [ -n "${AGG[$st]:-}" ] && S_COUNTS+="${S_COUNTS:+, }$st ${AGG[$st]}"; done
  for st in $(printf '%s\n' "${!AGG[@]}" | sort); do
    case $st in RUNNING|PENDING|COMPLETED) continue ;; esac
    S_COUNTS+="${S_COUNTS:+, }$st ${AGG[$st]}"
  done
  [ -n "$S_COUNTS" ] || S_COUNTS="no job seen yet"
  S_FAILED=none
  if [ ${#failed_items[@]} -gt 0 ]; then
    S_FAILED=; n=0
    for f in "${failed_items[@]}"; do n=$(( n + 1 )); [ "$n" -le 4 ] && S_FAILED+="${S_FAILED:+; }$f"; done
    [ "$n" -gt 4 ] && S_FAILED+="; (+$(( n - 4 )) more)"
  fi
}

# ETA report. Reads the analyzer output (ETA| lines) from file $2; $1 = 1 when the ids are a chain (stages are added),
# 0 when they are parallel jobs (the slowest counts); the remaining arguments are the ids in stage order.
# Sets ETA_LINES (array), ETA_TOTAL_SEC (-1 when there is no estimate) and ETA_METHOD.
cw_eta_report() {
  local chain=$1 file=$2; shift 2
  local tag b name kind rem bound text order=("$@") n=0 sum=0 max=0 nnone=0 nfail=0 nest=0 idsnone= total_txt= when
  local -A EK=() ER=() ET=()
  while IFS='|' read -r tag b name kind rem bound text; do
    [ "$tag" = ETA ] || continue
    EK[$b]=$kind; ER[$b]=$rem; ET[$b]=$text
  done <"$file"
  [ ${#order[@]} -gt 0 ] || mapfile -t order < <(printf '%s\n' "${!EK[@]}" | sort -n)
  ETA_LINES=(); ETA_TOTAL_SEC=-1
  for b in "${order[@]}"; do
    [ -n "${EK[$b]:-}" ] || continue
    ETA_LINES+=("${ET[$b]}"); n=$(( n + 1 ))
    case ${EK[$b]} in
      done) ;;
      failed) nfail=$(( nfail + 1 )) ;;
      est) nest=$(( nest + 1 )); sum=$(( sum + ER[$b] )); [ "${ER[$b]}" -gt "$max" ] && max=${ER[$b]} ;;
      none) nnone=$(( nnone + 1 )); idsnone+="$b " ;;
    esac
  done
  if [ "$n" -gt 1 ] || [ "$chain" = 1 ]; then
    local val=$max label="slowest of $n parallel jobs"
    [ "$chain" = 1 ] && { val=$sum; label="chain of $n stages, stages added"; }
    if [ "$nfail" -gt 0 ]; then total_txt="total: no estimate, $nfail of the $n ids ended with failures"; [ "$chain" = 1 ] && total_txt+=" (later stages will not run)"
    elif [ "$nnone" -gt 0 ]; then
      total_txt="total: no estimate yet (no throughput basis for ${idsnone% })"
      [ "$nest" -gt 0 ] && total_txt+="; the part with a basis needs about $(cw_fmt_ms $(( val * 1000 )))"
    else
      ETA_TOTAL_SEC=$val; when=$(cw_clock $(( $(date +%s) + val )))
      total_txt="total ($label): about $(cw_fmt_ms $(( val * 1000 ))) left, until about $when"
    fi
    ETA_LINES+=("$total_txt")
  elif [ "$n" = 1 ] && [ "$nest" = 1 ]; then
    ETA_TOTAL_SEC=$sum; when=$(cw_clock $(( $(date +%s) + sum ))); ETA_LINES+=("expected end about $when")
  fi
  ETA_METHOD="method: median sacct Elapsed of the finished tasks; pending tasks packed onto the slots running now (running tasks credited with their elapsed time); chain stages added; no finished task = no estimate"
}
