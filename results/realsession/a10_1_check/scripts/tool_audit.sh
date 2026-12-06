#!/bin/bash
# tool_audit.sh LABEL <tool args...> : as tool.sh, but the tool runs inside audit_run.py (an observing audit hook); writes $R/work/LABEL/audit.json
. "$(dirname "$0")/env.sh"
S=$(dirname "$(readlink -f "$0")")
LABEL="$1"; shift
W=$R/work/$LABEL
mkdir -p "$W/cwd" || exit 1
export PYTHONPATH=$CP:$CP/pipeline PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 TMPDIR=$R/tmp A101_ROOT=$CP
printf '%q ' python -u audit_run.py "$W/audit.json" "$@" > "$W/cmd.txt"; echo >> "$W/cmd.txt"
t0=$(date '+%F %T')
( cd "$W/cwd" && nice -n 10 $PY -u "$S/audit_run.py" "$W/audit.json" "$@" > "$W/stdout.txt" 2> "$W/stderr.txt" )
rc=$?
t1=$(date '+%F %T')
echo "$rc" > "$W/rc.txt"
printf '%s\t%s\t%s\t%s\t%s\n' "$LABEL" "$t0" "$t1" "$rc" "$(cat "$W/cmd.txt")" >> "$CK/commands_run.tsv"
exit $rc
