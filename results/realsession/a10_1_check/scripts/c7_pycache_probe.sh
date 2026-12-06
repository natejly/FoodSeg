#!/bin/bash
# E8 follow-up: why the tests added one bytecode cache to the extraction.  Reproduces it on two scratch copies of the two files involved (k8_indep.py, k8_indep_b.py of the clean extraction),
# with PYTHONDONTWRITEBYTECODE=1 set as in every run of this check:  A = `python -I` (what PAR's test helper indep_b() does), B = `python -I -B`.  Writes ../c7_pycache_probe.txt.
. "$(dirname "$0")/env.sh"
OUT=$CK/c7_pycache_probe.txt
SRC=$CP/results/par_kcal/scripts
{
echo "E8 follow-up (read from files, run $(date '+%F %T %Z')): the strict manifest comparison found ONE added file in the extraction after the tests:"
echo "  results/par_kcal/scripts/__pycache__/k8_indep.cpython-310.pyc  ($(stat -c '%s bytes, written %y' $CP/results/par_kcal/scripts/__pycache__/k8_indep.cpython-310.pyc | cut -c1-48))"
echo "The tests started at $(grep -a '^c7_tests	' $CK/commands_run.tsv | cut -f2) and ended at $(grep -a '^c7_tests	' $CK/commands_run.tsv | cut -f3) (commands_run.tsv, label c7_tests)."
echo
echo "How PAR's test code runs the independent check (pipeline/tests/test_par_kcal_session.py of the extraction):"
grep -n 'def indep\|subprocess.run(\[sys.executable' $CP/pipeline/tests/test_par_kcal_session.py | cut -c1-220
echo "How k8_indep_b.py loads k8_indep.py (results/par_kcal/scripts/k8_indep_b.py):"
grep -n 'def _load_k8\|spec_from_file_location\|exec_module\|^K = _load_k8' $SRC/k8_indep_b.py | cut -c1-200
echo
for mode in A B; do
  rm -rf $R/pyc_probe_$mode; mkdir -p $R/pyc_probe_$mode/scripts; cp $SRC/k8_indep.py $SRC/k8_indep_b.py $R/pyc_probe_$mode/scripts/
done
echo "Probe A (scratch copy of the two files, no cache before: $(find $R/pyc_probe_A -name '*.pyc' | wc -l) .pyc):  env PYTHONDONTWRITEBYTECODE=1 nice -n 10 python -I scripts/k8_indep_b.py --dir /nonexistent_dir_for_probe"
nice -n 10 env PYTHONDONTWRITEBYTECODE=1 $PY -I $R/pyc_probe_A/scripts/k8_indep_b.py --dir /nonexistent_dir_for_probe > $R/pyc_probe_A/out.txt 2>&1
echo "  exit status $? (the script then stops because the folder does not exist: $(tail -n 1 $R/pyc_probe_A/out.txt | cut -c1-110))"
echo "  .pyc files after: $(find $R/pyc_probe_A -name '*.pyc' | wc -l) $(find $R/pyc_probe_A -name '*.pyc' -printf '(%P, %s bytes)')"
echo "Probe B (the same, with -B):  env PYTHONDONTWRITEBYTECODE=1 nice -n 10 python -I -B scripts/k8_indep_b.py --dir /nonexistent_dir_for_probe"
nice -n 10 env PYTHONDONTWRITEBYTECODE=1 $PY -I -B $R/pyc_probe_B/scripts/k8_indep_b.py --dir /nonexistent_dir_for_probe > $R/pyc_probe_B/out.txt 2>&1
echo "  exit status $?; .pyc files after: $(find $R/pyc_probe_B -name '*.pyc' | wc -l)"
echo
echo "Reading: PYTHONDONTWRITEBYTECODE=1 does not act under python -I (isolated mode ignores the PYTHON* variables), and k8_indep_b.py loads k8_indep.py by path, so Python caches its bytecode in a __pycache__ next to it;"
echo "the file is written by PAR's test code (the helper that starts python -I k8_indep_b.py), not by the tool; -I -B does not write it.  python: $($PY -V 2>&1)"
} > $OUT
rm -rf $R/pyc_probe_A $R/pyc_probe_B
cat $OUT
