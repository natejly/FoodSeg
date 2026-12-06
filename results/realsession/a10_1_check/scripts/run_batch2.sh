#!/bin/bash
# Batch 2 (sequential): the three cases of the arm-file message (C6).  c6a = MAIN's pair of the A10 check (run A2: a8 three_volumes + the driver's per_item_all.csv + sample2 sheet + the A9
# support file as committed; the towel scan is plate P02 in the A9 file and P01 in the a8 file); c6b, c6c = the sheets and files of MAIN's step B3 with a synthetic arm file.
. "$(dirname "$0")/env.sh"
I=$R/inputs; S=$(dirname "$0")
B3="--three-volumes $I/sess_a9/out/results/three_volumes.csv --per-item $I/sess_a9/out/results/per_item_all.csv --items $I/sess_a9/items.csv"
$S/tool.sh c6a_pair_no_key   readout --three-volumes $I/results/realsession/a8_rehearsal/three_volumes.csv --per-item $I/driver_a3/per_item_all.csv --items $I/data/real_session/sample2/items.csv --arm-file $I/results/realsession/a9_rehearsal/support_items.csv --out $R/work/c6a_pair_no_key/out
$S/tool.sh c6b_empty_volumes readout $B3 --arm-file $R/synth/armfile_empty_volumes.csv --out $R/work/c6b_empty_volumes/out
$S/tool.sh c6c_no_vol_column readout $B3 --arm-file $R/synth/armfile_no_volume_columns.csv --out $R/work/c6c_no_vol_column/out
echo "batch 2 finished $(date '+%F %T')" > $R/logs/batch2.done
