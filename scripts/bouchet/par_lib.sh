# par_lib.sh - source it, do not run it.  The only way the par_* scripts talk to Bouchet (docs/POSE_REALISTIC.md amendment A1.9): ONE short ssh call at a time, through the lock file that
# scripts/tools/cluster_wait.sh / cluster_lib.sh (branch worktree-state-of-work-and-fixes) use for every ssh call on this machine, so that the single shared control connection never sees two
# sessions at once.  Same form as cw_ssh of cluster_lib.sh: a random pause, flock on the shared lock file, `timeout` around the ssh call itself, fd 9 closed for ssh.
#   par_ssh '<remote commands>' [timeout seconds]        stdout of the remote commands is stdout; remote stdin is /dev/null
#   par_ssh_stdin '<remote commands>' [timeout seconds]  the same with stdin forwarded (an upload); the lock is held for the whole call
# Exit codes of the helpers: ssh's own (255 = connection failure), 124 / 137 timeout, 98 lock busy, 97 lock file not writable.  Never loop on a failure: test once and report (CLAUDE.md, Cluster).
# The lock file follows CW_LOCK when the wait scripts' variable is set in the environment (the same default /tmp/cluster_wait_ssh.lock).
PAR_HOST=${PAR_HOST:-bouchet}
PAR_LOCK=${PAR_LOCK:-${CW_LOCK:-/tmp/cluster_wait_ssh.lock}}
PAR_LOCK_WAIT=${PAR_LOCK_WAIT:-120}
PAR_SSH_TIMEOUT=${PAR_SSH_TIMEOUT:-60}
PAR_JITTER_MS=${PAR_JITTER_MS:-1500}
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36

par_ssh_raw() {
  local cmd=$1 to=$2 jit
  if [ "${PAR_JITTER_MS:-0}" -gt 0 ] 2>/dev/null; then
    jit=$(( (RANDOM * 32768 + RANDOM) % (PAR_JITTER_MS + 1) ))
    sleep "$(awk -v m="$jit" 'BEGIN { printf "%.3f", m / 1000 }')"
  fi
  : >>"$PAR_LOCK" 2>/dev/null || { echo "par_ssh: cannot open the lock file $PAR_LOCK" >&2; return 97; }
  (
    flock -w "$PAR_LOCK_WAIT" 9 || { echo "par_ssh: lock busy for ${PAR_LOCK_WAIT} s" >&2; exit 98; }
    timeout -k 3 "$to" ssh -o BatchMode=yes -o ControlMaster=no -o 'ControlPath=~/.ssh/cm/%r@%h:%p' "$PAR_HOST" "$cmd" 9>&-
  ) 9>>"$PAR_LOCK"
}

par_ssh() { par_ssh_raw "$1" "${2:-$PAR_SSH_TIMEOUT}" </dev/null; }

par_ssh_stdin() { par_ssh_raw "$1" "${2:-120}"; }
