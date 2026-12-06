#!/bin/bash
# Batch 3 (sequential): audit runs (C8) and the tamper test (X4).
. "$(dirname "$0")/env.sh"
I=$R/inputs; P=$R/par_committed/results/par_kcal/k8; S=$(dirname "$(readlink -f "$0")")
REH="--three-volumes $I/results/realsession/a8_rehearsal/three_volumes.csv --items $I/data/real_session/sample2/items.csv --fetch $I/results/realsession/a3_tv_rehearsal/fetch --rehearsal"
B3="--three-volumes $I/sess_a9/out/results/three_volumes.csv --per-item $I/sess_a9/out/results/per_item_all.csv --items $I/sess_a9/items.csv --arm-file $I/results/realsession/a9_rehearsal/support_items.csv"
# A1: the registered rehearsal command (no F2 option) under the audit hook; A2: the registered session command of the note's point 3 (F2 as registered, with an arm file) on the files of step B3
$S/tool_audit.sh a1_audit_c3      readout $REH --out $R/work/a1_audit_c3/out
$S/tool_audit.sh a2_audit_f2_b3   readout $B3 --version2 --f2-status registered --out $R/work/a2_audit_f2_b3/out
$S/tool_audit.sh a3_audit_b3_noF2 readout $B3 --out $R/work/a3_audit_b3_noF2/out
$PY -I $S/compare_dirs.py $R/work/a1_audit_c3/out $P/rehearsal --expect-differ run.json > $CK/a1_audit_run_outputs_vs_committed_rehearsal.txt
$PY -I $S/compare_dirs.py $R/work/a3_audit_b3_noF2/out $R/work/c4_B3/out --expect-differ run.json > $CK/a3_audit_run_outputs_vs_c4_B3.txt
$PY -I $S/g6_check.py $R/work/a2_audit_f2_b3/out $R/work/c4_B3/out $CK/g6_recheck_session_form.txt
# X4: tamper test: a second clean extraction of the tool commit, the two data files linked, ONE byte appended to results/par_kcal/v2/table.json; the registered F2 command must stop with exit status 2
T=$R/tool_tampered; rm -rf $T; mkdir $T
( cd $M && nice -n 10 git archive $TOOLC | nice -n 10 tar -x -C $T )
mkdir -p $T/data/fndds; ln -s /home/nate/Thesis/data/nutrition_local.csv $T/data/nutrition_local.csv; ln -s /home/nate/Thesis/data/fndds/fndds_2019_2020_per100g.csv $T/data/fndds/fndds_2019_2020_per100g.csv
printf ' ' >> $T/results/par_kcal/v2/table.json
$S/tool_alt.sh $T x4_tamper readout $REH --version2 --f2-status registered --out $R/work/x4_tamper/out
# control: the same extraction without the F2 options still runs (version 1 and S do not depend on the version-2 files)
$S/tool_alt.sh $T x4_tamper_control_noF2 readout $REH --out $R/work/x4_tamper_control_noF2/out
echo "batch 3 finished $(date '+%F %T')" > $R/logs/batch3.done
