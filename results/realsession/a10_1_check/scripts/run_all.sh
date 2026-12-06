#!/bin/bash
# waits for batch 1, then batch 2, batch 3, the tests; then the checks that need no judgment (C6 script)
. "$(dirname "$0")/env.sh"
S=$(dirname "$(readlink -f "$0")")
until [ -f $R/logs/batch1.done ]; do sleep 5; done
$S/run_batch2.sh
$PY -I $S/c6_check.py $R/work $CK/c6_arm_file_message.txt > $R/logs/c6_check.log 2>&1
$S/run_batch3.sh
$S/run_tests.sh
echo "all finished $(date '+%F %T')" > $R/logs/all.done
