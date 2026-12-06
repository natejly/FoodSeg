#!/bin/bash
# C7: ONE wait for the tool's 37 tests, which run in two processes:
#   process 1 (run_all.sh -> run_tests.sh): all 37 tests in file order, -q (one dot per test), started 16:04 CST
#   process 2 (run_tests_b.sh): tests 31 to 37 by node id with -v, started 16:31 CST
# Process 1 would repeat tests 31 to 37 after its 30th test; this script ends the wait when EITHER process 1 has finished all 37 by itself (logs/all.done) OR process 2 is done and process 1 has printed
# at least 30 dots (tests 1 to 30 passed) -- in that case it stops process 1 (run_all.sh first, so that it writes no all.done), and writes work/c7_tests/stopped_by_main_worker.txt.  A failure ('F' or 'E' in the
# dots of process 1, or a failing process 2) also ends the wait.  It prints the state and exits; make_verification.py reads the two records.
. "$(dirname "$0")/env.sh"
W1=$R/work/c7_tests; W2=$R/work/c7_tests_b
dots() { grep -a -o '^[.FEsxX]*' $W1/stdout.txt 2>/dev/null | head -c 2000 | tr -cd '.' | wc -c; }
bad()  { grep -a -o '^[.FEsxX]*' $W1/stdout.txt 2>/dev/null | head -c 2000 | tr -cd 'FE' | wc -c; }
while true; do
  if [ -f $W1/rc.txt ]; then echo "process 1 finished all 37 tests by itself (exit status $(cat $W1/rc.txt)) at $(date '+%F %T')"; [ "$(cat $W1/rc.txt)" = "0" ] && exit 0 || exit 3; fi
  d=$(dots); b=$(bad)
  if [ "$b" -gt 0 ]; then echo "FAILURE in process 1: $b F/E among $d dots at $(date '+%F %T')"; exit 3; fi
  if [ -f $W2/done ]; then
    if [ "$(cat $W2/rc.txt)" != "0" ]; then echo "FAILURE in process 2 (exit status $(cat $W2/rc.txt)) at $(date '+%F %T')"; exit 3; fi
    if [ "$d" -ge 30 ]; then
      pkill -f 'scripts/run_all.sh'; pkill -f 'scripts/run_tests.sh'; pkill -f "pytest -q -p no:cacheprovider --basetemp=$W1/basetemp"
      sleep 2
      { echo "process 1 stopped by MAIN's worker at $(date '+%F %T') after $d dots (tests 1 to 30 of 37 passed, no F or E), before it repeated tests 31 to 37, which process 2 had run by node id with -v (exit status $(cat $W2/rc.txt))"; } > $W1/stopped_by_main_worker.txt
      cat $W1/stopped_by_main_worker.txt; exit 0
    fi
  fi
  sleep 10
done
