#!/bin/bash
# MF3D ARMS (track MAIN/mf3d-arms): the last job of the chain writes the done marker $V/DONE once EVERY chain job has ended (afterany), whatever their states; when a chain job did not complete it also writes $V/FAILED.
#   bash mfa_done.sh V ID1,ID2,...        first line: time, RESULT=ALL_COMPLETED | NOT_ALL_COMPLETED, number of chain jobs not COMPLETED; then the sacct table (JobID|JobName|Partition|State|ExitCode|Elapsed|ElapsedRaw|AllocTRES)
# A copy of vrs_done.sh (MAIN/valrep) plus the FAILED marker (cluster_wait.sh --fail-marker wins over --marker, so a failed chain is not mistaken for a finished one).
set -u
V=${1:?V}; IDS=${2:?comma separated job ids}
T=$(mktemp)
sacct -n -P -X -j "$IDS" -o JobID,JobName,Partition,State,ExitCode,Elapsed,ElapsedRaw,AllocTRES%60 > "$T" 2>&1
NBAD=$(awk -F'|' '$4!="COMPLETED"' "$T" | wc -l)
if [ "$NBAD" = 0 ]; then RES=ALL_COMPLETED; else RES=NOT_ALL_COMPLETED; fi
{ echo "$(date -Is) RESULT=$RES jobs_not_completed=$NBAD"; cat "$T"; } > "$V/DONE.tmp"
if [ "$NBAD" != 0 ]; then cp "$V/DONE.tmp" "$V/FAILED"; fi
mv "$V/DONE.tmp" "$V/DONE"
rm -f "$T"
