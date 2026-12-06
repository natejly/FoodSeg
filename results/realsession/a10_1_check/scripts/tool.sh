#!/bin/bash
# tool.sh LABEL <tool args...>
# Runs PAR's session read-out tool from the CLEAN extraction of its tool commit (never from PAR's worktree), under nice, from a scratch working
# folder that is NOT the extraction.  PYTHONPATH = the extraction and its pipeline folder (as point 7 of A10 says).
# Writes $R/work/LABEL/{stdout.txt,stderr.txt,rc.txt,cmd.txt} and appends one line to $CK/commands_run.tsv (label, start, end, exit code, command).
. "$(dirname "$0")/env.sh"
LABEL="$1"; shift
W=$R/work/$LABEL
mkdir -p "$W/cwd" || exit 1
export PYTHONPATH=$CP:$CP/pipeline PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 TMPDIR=$R/tmp
printf '%q ' python -u -m eval.par_kcal_session "$@" > "$W/cmd.txt"; echo >> "$W/cmd.txt"
t0=$(date '+%F %T')
( cd "$W/cwd" && nice -n 10 $PY -u -m eval.par_kcal_session "$@" > "$W/stdout.txt" 2> "$W/stderr.txt" )
rc=$?
t1=$(date '+%F %T')
echo "$rc" > "$W/rc.txt"
printf '%s\t%s\t%s\t%s\t%s\n' "$LABEL" "$t0" "$t1" "$rc" "$(cat "$W/cmd.txt")" >> "$CK/commands_run.tsv"
exit $rc
