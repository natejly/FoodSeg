#!/bin/bash
# tool_alt.sh CP_ALT LABEL <tool args...> : as tool.sh but from another extraction (used for the tamper test only)
. "$(dirname "$0")/env.sh"
CP="$1"; shift
LABEL="$1"; shift
W=$R/work/$LABEL
mkdir -p "$W/cwd" || exit 1
export PYTHONPATH=$CP:$CP/pipeline PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 TMPDIR=$R/tmp
printf '%q ' "(extraction $CP)" python -u -m eval.par_kcal_session "$@" > "$W/cmd.txt"; echo >> "$W/cmd.txt"
t0=$(date '+%F %T')
( cd "$W/cwd" && nice -n 10 $PY -u -m eval.par_kcal_session "$@" > "$W/stdout.txt" 2> "$W/stderr.txt" )
rc=$?
t1=$(date '+%F %T')
echo "$rc" > "$W/rc.txt"
printf '%s\t%s\t%s\t%s\t%s\n' "$LABEL" "$t0" "$t1" "$rc" "$(cat "$W/cmd.txt")" >> "$CK/commands_run.tsv"
exit $rc
