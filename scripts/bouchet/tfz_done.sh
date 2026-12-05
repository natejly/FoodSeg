#!/bin/bash
# TRAIN DEV frozen-arms run (track MAIN/traindev): the last job of the chain writes the done marker $V/DONE once EVERY chain job has ended (afterany), whatever their states.
#   bash tfz_done.sh V ID1,ID2,...        first line: time, RESULT=ALL_COMPLETED | NOT_ALL_COMPLETED, number of chain jobs not COMPLETED; then the sacct table (JobID|JobName|Partition|State|ExitCode|Elapsed|ElapsedRaw|AllocTRES)
set -u
V=${1:?V}; IDS=${2:?comma separated job ids}
T=$(mktemp)
sacct -n -P -X -j "$IDS" -o JobID,JobName,Partition,State,ExitCode,Elapsed,ElapsedRaw,AllocTRES%60 > "$T" 2>&1
NBAD=$(awk -F'|' '$4!="COMPLETED"' "$T" | wc -l)
if [ "$NBAD" = 0 ]; then RES=ALL_COMPLETED; else RES=NOT_ALL_COMPLETED; fi
{ echo "$(date -Is) RESULT=$RES jobs_not_completed=$NBAD"; cat "$T"; } > "$V/DONE.tmp"
mv "$V/DONE.tmp" "$V/DONE"
rm -f "$T"
