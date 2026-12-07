#!/bin/bash
# Rehearsal 2: waits for the four full-size units (r2_arms_A, r2_arms_B, r2_rec_A, r2_rec_B), then maps, compares, compares rows and summarizes.  Output: finish_summary.txt, cmp_<L>.json, cmprows_<L>_<root>.json, finish.log
W=/home/nate/data/foodseg_main/confirm2/rehearsal2; WT=/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes
cd $W; export PYTHONPATH=$WT/pipeline:$WT; REC=$WT/pipeline/tools/c2_recompute.py; : > finish.log
sleep 20; while systemctl --user is-active --quiet r2_arms_A r2_arms_B r2_rec_A r2_rec_B 2>/dev/null; do sleep 30; done
echo "units ended $(date '+%F %T')" >> finish.log
for L in A B; do
  P=""; [ $L = A ] && P=published; R="main v3b_nom"; [ $L = B ] && R="main rep2 rep3"
  if [ ! -s out_rec_$L/recompute.json ] || [ ! -s out_arms_$L/stage2/summary_arms.json ]; then echo "$L: an output is missing" >> finish.log; continue; fi
  python3 make_mapping.py out_rec_$L/recompute.json out_arms_$L/stage2/summary_arms.json map_$L.json unm_$L.json $P > mapping_$L.log 2>&1
  python3 $REC compare --recompute out_rec_$L/recompute.json --scorer out_arms_$L/stage2/summary_arms.json --mapping map_$L.json --report cmp_$L.json > cmp_$L.log 2>&1; echo "compare $L exit $?" >> finish.log
  for r in $R; do
    if [ -s out_rec_$L/joined_$r.csv ]; then python3 prep_rows.py out_rec_$L/joined_$r.csv out_arms_$L/stage2/joined/items_$r.csv /tmp/r2f_mine_${L}_$r.csv /tmp/r2f_theirs_${L}_$r.csv
      python3 $REC compare-rows --joined /tmp/r2f_mine_${L}_$r.csv --scorer-rows /tmp/r2f_theirs_${L}_$r.csv --mapping rowmap.json --report cmprows_${L}_$r.json > cmprows_${L}_$r.log 2>&1; echo "compare-rows $L $r exit $?" >> finish.log
    else echo "$L $r: no joined rows of the recomputation" >> finish.log; fi
  done
done
python3 finish_summary.py > /dev/null 2>> finish.log; echo "finished $(date '+%F %T')" >> finish.log
