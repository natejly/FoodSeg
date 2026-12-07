#!/bin/bash
# CONFIRM-2 marker job (the last job of the one command): writes $BASE/RUN_DONE once EVERY job of the launch has ended (afterany), whatever their states.  It reads Slurm accounting only; it touches no run data.
#   bash frz_c2_done.sh BASE ID1,ID2,...       first line: time, RESULT=ALL_COMPLETED | NOT_ALL_COMPLETED, jobs_not_completed, the GPU partitions used (count per partition), the gate's record (gate_record=PASS | missing | FAIL: c2_gate_record of frz_c2_once.sh) and the pin verdict;
#                                              then the sacct table (JobID|JobName|Partition|NodeList|State|ExitCode|Elapsed|ElapsedRaw|AllocTRES).  env: C2_GPU_PART (the pinned partition; none or empty = no pin)
set -u
BASE=${1:?BASE}; IDS=${2:?comma separated job ids}
T=$(mktemp)
sacct -n -P -X -j "$IDS" -o JobID,JobName,Partition,NodeList,State,ExitCode,Elapsed,ElapsedRaw,AllocTRES%60 > "$T" 2>&1
NBAD=$(awk -F'|' '$5!="COMPLETED"' "$T" | wc -l)
if [ "$NBAD" = 0 ]; then RES=ALL_COMPLETED; else RES=NOT_ALL_COMPLETED; fi
GPUP=$(awk -F'|' '$3 ~ /^gpu/ {print $3}' "$T" | sort | uniq -c | awk '{printf "%s=%s ", $2, $1}')
PART=${C2_GPU_PART:-none}
GR=unknown      # the gate job's record in BASE: PASS, missing (the gate was lost: its dependents started unchecked) or FAIL
if [ -f "$(dirname "$0")/frz_c2_once.sh" ]; then . "$(dirname "$0")/frz_c2_once.sh"; GR=$(c2_gate_record "$BASE" 2>/dev/null); GR=${GR#gate record }; fi
if [ "$PART" = none ] || [ -z "$PART" ]; then PIN=off
elif [ -n "$(awk -F'|' -v p="$PART" '$3 ~ /^gpu/ && $3 != p' "$T")" ]; then PIN=VIOLATED; else PIN=ok; fi
( set -o noclobber; { echo "$(date -Is) RESULT=$RES jobs_not_completed=$NBAD gpu_partitions=${GPUP:-none} gate_record=$GR gpu_pin=$PART:$PIN"; cat "$T"; } > "$BASE/RUN_DONE" ) || { echo "RUN_DONE exists or cannot be written" >&2; rm -f "$T"; exit 1; }
rm -f "$T"
