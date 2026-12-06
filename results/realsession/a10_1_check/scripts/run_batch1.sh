#!/bin/bash
# Batch 1 (sequential, one tool process at a time): C5a, C5b (F2 on the rehearsal inputs) and X1, X2 (the A9 rehearsal inputs of MAIN's step B3 with --rehearsal, without and with --version2).
. "$(dirname "$0")/env.sh"
I=$R/inputs; P=$R/par_committed/results/par_kcal/k8; S=$(dirname "$0")
REH="--three-volumes $I/results/realsession/a8_rehearsal/three_volumes.csv --items $I/data/real_session/sample2/items.csv --fetch $I/results/realsession/a3_tv_rehearsal/fetch --rehearsal"
A9="--three-volumes $I/sess_a9/out/results/three_volumes.csv --per-item $I/sess_a9/out/results/per_item_all.csv --items $I/sess_a9/items.csv --arm-file $I/results/realsession/a9_rehearsal/support_items.csv --rehearsal"
$S/tool.sh c5a_v2        readout $REH --version2 --out $R/work/c5a_v2/out
$S/tool.sh c5b_v2reg     readout $REH --version2 --f2-status registered --out $R/work/c5b_v2reg/out
$S/tool.sh x1_a9         readout $A9 --out $R/work/x1_a9/out
$S/tool.sh x2_a9_v2      readout $A9 --version2 --out $R/work/x2_a9_v2/out
$PY -I $S/compare_dirs.py $R/work/c5a_v2/out    $P/rehearsal_v2     --expect-differ run.json > $CK/c5a_compare_v2_vs_rehearsal_v2.txt
$PY -I $S/compare_dirs.py $R/work/c5b_v2reg/out $P/rehearsal_v2     --expect-differ run.json,tables.md > $CK/c5b_compare_v2reg_vs_rehearsal_v2.txt
$PY -I $S/compare_dirs.py $R/work/x1_a9/out     $P/rehearsal_a9     --expect-differ run.json > $CK/x1_compare_a9_vs_rehearsal_a9.txt
$PY -I $S/compare_dirs.py $R/work/x2_a9_v2/out  $P/rehearsal_a9_v2  --expect-differ run.json > $CK/x2_compare_a9_v2_vs_rehearsal_a9_v2.txt
diff $P/rehearsal_v2/tables.md $R/work/c5b_v2reg/out/tables.md > $CK/c5_tables_md_diff_registered_vs_committed_v2.txt
diff $R/work/c5a_v2/out/tables.md $R/work/c5b_v2reg/out/tables.md > $CK/c5_tables_md_diff_registered_vs_exploratory_rerun.txt
echo "batch 1 finished $(date '+%F %T')" > $R/logs/batch1.done
