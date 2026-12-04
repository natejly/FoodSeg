# replay.sh - sourced by the stub ssh / squeue / sacct. Scenario files hold, per call number N (N-th ssh call of the test):
#   @squeue N / @sacct N / @sacct_recent N     the raw command output from call N on (until a later section replaces it)
#   @squeue_rc N RC / @sacct_rc N RC           exit code from call N on
#   @ssh N MODE...                             behaviour of exactly call N: ok | hang | fail RC MESSAGE...
#   @ssh_from N MODE...                        behaviour from call N on
#   @touch N PATH                              create $STUB_WORK/PATH before call N runs
# An empty section is an empty output (a scheduler that answers nothing).

# stub_section KIND N -> content of the section "@KIND k" with the largest k <= N
stub_section() {
  awk -v kind="@$1" -v n="$2" '
    /^@/ { cap = 0; if ($1 == kind && ($2 + 0) <= n && ($2 + 0) >= best) { best = $2 + 0; buf = ""; cap = 1 } ; next }
    cap { buf = buf $0 "\n" }
    END { printf "%s", buf }' "$STUB_SCENARIO"
}
# stub_value KIND N -> the rest of the line of the "@KIND k ..." directive with the largest k <= N (empty if none)
stub_value() {
  awk -v kind="@$1" -v n="$2" '
    $1 == kind && ($2 + 0) <= n && ($2 + 0) >= best { best = $2 + 0; v = $0; sub(/^[^ ]+ +[^ ]+ */, "", v); val = v; have = 1 }
    END { if (have) print val }' "$STUB_SCENARIO"
}
# stub_exact KIND N -> the rest of the line of "@KIND N ..." (exact N)
stub_exact() {
  awk -v kind="@$1" -v n="$2" '
    $1 == kind && ($2 + 0) == n { v = $0; sub(/^[^ ]+ +[^ ]+ */, "", v); print v }' "$STUB_SCENARIO"
}
