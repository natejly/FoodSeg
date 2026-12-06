#!/bin/bash
# C7, second process: tests 31 to 37 of the tool's test file (the version-2 group) with -v, started while the first process (run_tests.sh, all 37 in file order) was still working through tests 16 to 30.
# Together they cover the 37 tests: the first process's dots 1 to 30 and this process's seven named results.  Writes $R/work/c7_tests_b/{stdout.txt,stderr.txt,rc.txt,done}.
. "$(dirname "$0")/env.sh"
W=$R/work/c7_tests_b; mkdir -p $W/cwd
export PYTHONPATH=$CP:$CP/pipeline PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 TMPDIR=$R/tmp
T=$CP/pipeline/tests/test_par_kcal_session.py
IDS="$T::test_version2_path_on_the_real_frozen_files $T::test_the_alias_rule_an_alias_of_the_sheet_reaches_the_row_only_when_its_food_has_one $T::test_an_arm_file_that_joins_on_no_row_says_so $T::test_an_arm_file_that_joins_records_the_join_and_prints_nothing $T::test_a_version_2_hash_that_differs_stops_the_run_before_the_folder_is_read $T::test_version2_excludes_the_table_options $T::test_the_independent_check_b_covers_version_2_and_the_arm_file"
t0=$(date '+%F %T')
( cd $W/cwd && nice -n 10 $PY -m pytest -v -p no:cacheprovider --basetemp=$W/basetemp $IDS > $W/stdout.txt 2> $W/stderr.txt )
rc=$?
echo $rc > $W/rc.txt
printf '%s\t%s\t%s\t%s\t%s\n' c7_tests_b "$t0" "$(date '+%F %T')" "$rc" "python -m pytest -v -p no:cacheprovider --basetemp=$W/basetemp <tests 31 to 37 of $T> (cwd $W/cwd, PYTHONPATH=$CP:$CP/pipeline)" >> $CK/commands_run.tsv
date '+%F %T' > $W/done
exit $rc
