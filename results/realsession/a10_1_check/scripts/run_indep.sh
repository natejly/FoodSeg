#!/bin/bash
# X5: PAR's own standard-library check (results/par_kcal/scripts/k8_indep_b.py of the extraction; python -I -B: isolated, writes no bytecode) on the output folders of MAIN's re-runs.
. "$(dirname "$0")/env.sh"
for lab in c3_rehearsal c5a_v2 c5b_v2reg x1_a9 x2_a9_v2 a2_audit_f2_b3 a3_audit_b3_noF2; do
  [ -f $R/work/$lab/out/run.json ] || { echo "$lab: no output" ; continue; }
  t0=$(date '+%F %T')
  nice -n 10 $PY -I -B $CP/results/par_kcal/scripts/k8_indep_b.py --dir $R/work/$lab/out > $CK/x5_indep_check_$lab.txt 2>&1
  rc=$?
  printf '%s\t%s\t%s\t%s\t%s\n' "x5_indep_$lab" "$t0" "$(date '+%F %T')" "$rc" "python -I -B $CP/results/par_kcal/scripts/k8_indep_b.py --dir $R/work/$lab/out" >> $CK/commands_run.tsv
  echo "$lab rc=$rc: $(grep -h 'RESULT' $CK/x5_indep_check_$lab.txt | tail -1)"
done
