#!/bin/bash
# Fetch the small result files of the A11 chain (one tar stream of $S/realsession_a11/TAG/fetch_a11) and, if CHAIN_JOBS is given, the accounting of its jobs (sacct: elapsed, CPU time, peak memory) for the cost report.
#   bash scripts/bouchet/rs_ss_fetch.sh OUT_DIR TAG [JOB_IDS_COMMA_LIST]      -> OUT_DIR/fetch_a11/ (and OUT_DIR/sacct.psv)
set -euo pipefail
OUT=${1:?local out dir}; TAG=${2:?tag}; JOBS=${3:-}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH=${RS_SSH:-ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p}
mkdir -p "$OUT/fetch_a11"
$SSH bouchet "test -f $S/realsession_a11/$TAG/fetch_a11/DONE && cd $S/realsession_a11/$TAG/fetch_a11 && tar -c ." | tar -x -C "$OUT/fetch_a11"
[ -f "$OUT/fetch_a11/DONE" ] || { echo "the chain's DONE marker is not there: nothing fetched" >&2; exit 2; }
if [ -n "$JOBS" ]; then $SSH bouchet "sacct -j $JOBS --format=JobID%-18,JobName%-14,Partition%-12,AllocCPUS,Elapsed,CPUTime,MaxRSS,State,ExitCode -P" > "$OUT/sacct.psv" || true; fi
$SSH bouchet "cat $S/realsession_a11/$TAG/gpu_summary.json 2>/dev/null" > "$OUT/gpu_summary.json" || true
echo "fetched $(find "$OUT/fetch_a11" -type f | wc -l) files into $OUT/fetch_a11"
