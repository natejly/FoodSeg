#!/bin/bash
# cluster_eta.sh - finish estimate for Slurm jobs on Bouchet, from MEASURED throughput (never a guess).
#
#   bash scripts/tools/cluster_eta.sh --jobs 35725292,35725293      parallel jobs: the slowest counts
#   bash scripts/tools/cluster_eta.sh --chain 35725292,35725293     dependency chain: the stages are added
#   bash scripts/tools/cluster_eta.sh --prefix vfz_                 every job of yours with that name prefix
#
# One ssh call (the same locked, timed-out call as cluster_wait.sh). For an array: "N of M tasks done, median task time T,
# about X minutes left at the current concurrency", from the Elapsed of the tasks already finished (sacct), the tasks
# running / pending now and the array throttle. Nothing finished yet -> "no estimate yet". Agents quote ETAs only from here.
# Exit: 0 answered | 3 cluster not reachable | 5 nothing matched | 64 usage. Reads job states only, never job output.
set -u
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# shellcheck source=cluster_lib.sh
. "$HERE/cluster_lib.sh" || exit 70

usage() {
  cat <<'EOF'
cluster_eta.sh (--jobs IDS | --chain IDS | --prefix NAME_PREFIX) [--recent-minutes N] [--ssh-timeout S]
  --jobs ID[,ID...]    plain or array job ids, running in parallel: the slowest counts
  --chain ID[,ID...]   the stages of a dependency chain in order: stage estimates are added
  --prefix P           every job of yours whose name starts with P (plus jobs of it that ended in the last --recent-minutes, default 10)
Prints, per id: "N of M tasks done, median task time T, about X min left at the current concurrency", or "no estimate yet".
EOF
}
die_usage() { printf 'cluster_eta.sh: %s (try --help)\n' "$1" >&2; exit 64; }

args=()
for a in "$@"; do case $a in --*=*) args+=("${a%%=*}" "${a#*=}") ;; *) args+=("$a") ;; esac; done
[ ${#args[@]} -gt 0 ] && set -- "${args[@]}" || set --

JOBS=(); CHAIN=0; PREFIX=; RECENT=10
while [ $# -gt 0 ]; do
  case $1 in
    --jobs|--chain)
      [ $# -ge 2 ] || die_usage "$1 needs a value"
      IFS=, read -ra _ids <<<"$2"
      for _id in "${_ids[@]}"; do
        cw_is_id "$_id" || die_usage "bad job id '$_id' (digits only: the plain or array job id)"
        [ -n "${EXPL[$_id]:-}" ] || { JOBS+=("$_id"); EXPL[$_id]=1; }
      done
      [ "$1" = --chain ] && CHAIN=1
      shift 2 ;;
    --prefix) [ $# -ge 2 ] || die_usage "$1 needs a value"; cw_is_prefix "$2" || die_usage "bad prefix '$2'"; PREFIX=$2; shift 2 ;;
    --recent-minutes) [ $# -ge 2 ] && [[ $2 =~ ^[0-9]+$ ]] || die_usage "--recent-minutes needs a whole number"; RECENT=$2; shift 2 ;;
    --ssh-timeout) [ $# -ge 2 ] && cw_is_num "$2" || die_usage "--ssh-timeout needs a number of seconds"; CW_SSH_TIMEOUT=$2; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) die_usage "unknown argument '$1'" ;;
  esac
done
[ ${#JOBS[@]} -gt 0 ] || [ -n "$PREFIX" ] || die_usage "nothing to estimate: give --jobs, --chain or --prefix"

CW_TMP=$(mktemp -d "${TMPDIR:-/tmp}/cluster_eta.XXXXXX") || exit 70
CW_OUT=$CW_TMP/out; CW_ERR=$CW_TMP/err; CW_MSF=$CW_TMP/ms; CW_AN=$CW_TMP/an
trap 'rm -rf "$CW_TMP"' EXIT
trap 'exit 143' TERM INT HUP

W_IDS=("${JOBS[@]}"); W_PFX=$PREFIX; W_MK=(); W_FMK=(); W_PREV=; W_FORCE=1; W_RECENT=0
[ -n "$PREFIX" ] && W_RECENT=$RECENT

# a failed call is retried twice (5 s apart); an answer is only used when squeue answered
for try in 1 2 3; do
  cw_poll
  if [ "$P_STATUS" = ok ] && [ "$SQOK" = 1 ]; then break; fi
  [ "$try" -lt 3 ] && sleep "${CW_ETA_RETRY_SLEEP:-5}"
done
if [ "$P_STATUS" != ok ] || [ "$SQOK" != 1 ]; then
  echo "cluster_eta: exit 3 - no answer from the cluster after 3 tries (${P_ERR:-squeue failed: ${SQERR:-no message}}): NEEDS THE OWNER if this persists; no estimate"
  exit 3
fi

cw_analyze eta >"$CW_AN"
cw_ingest "$CW_AN"
if [ ${#K_SEEN[@]} -eq 0 ]; then
  echo "cluster_eta: exit 5 - nothing matched (no queue entry or sacct record for ${JOBS[*]:-prefix $PREFIX})"
  exit 5
fi
cw_eta_report "$CHAIN" "$CW_AN" "${JOBS[@]}"
echo "cluster_eta: $(cw_clock); one ssh call, $(awk -v m="$CW_MS" 'BEGIN { printf "%.2f", m / 1000 }') s"
printf '%s\n' "${ETA_LINES[@]}" | cut -c1-230
echo "$ETA_METHOD"
exit 0
