#!/bin/bash
# C7: the tool's tests from the clean extraction (data files linked in), under nice; nothing is written into the extraction (no bytecode, no cache provider; temporary files under $R/work/c7_tests/basetemp)
. "$(dirname "$0")/env.sh"
W=$R/work/c7_tests; mkdir -p $W/cwd
export PYTHONPATH=$CP:$CP/pipeline PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 TMPDIR=$R/tmp
t0=$(date '+%F %T')
( cd $W/cwd && nice -n 10 $PY -m pytest -q -p no:cacheprovider --basetemp=$W/basetemp $CP/pipeline/tests/test_par_kcal_session.py > $W/stdout.txt 2> $W/stderr.txt )
rc=$?
t1=$(date '+%F %T')
echo $rc > $W/rc.txt
printf '%s\t%s\t%s\t%s\t%s\n' c7_tests "$t0" "$t1" "$rc" "python -m pytest -q -p no:cacheprovider --basetemp=$W/basetemp $CP/pipeline/tests/test_par_kcal_session.py (cwd $W/cwd, PYTHONPATH=$CP:$CP/pipeline)" >> $CK/commands_run.tsv
exit $rc
