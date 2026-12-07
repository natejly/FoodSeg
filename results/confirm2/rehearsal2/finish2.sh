#!/bin/bash
# Rehearsal 2, full size, round 2 (cheap): scorer view -> mapping v2 -> compare.  usage: finish2.sh   (writes view_<L>.log, map2_<L>.json, unm2_<L>.json, cmp2_<L>.json, cmp2_<L>.log)
W=/home/nate/data/foodseg_main/confirm2/rehearsal2; WT=/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes
cd $W; export PYTHONPATH=$WT/pipeline:$WT; REC=$WT/pipeline/tools/c2_recompute.py
for L in A B; do
  P=""; [ $L = A ] && P=published
  python3 scorer_view.py out_arms_$L/stage2/summary_arms.json out_arms_$L/stage2/summary_view.json > view_$L.log 2>&1
  python3 make_mapping2.py out_rec_$L/recompute.json out_arms_$L/stage2/summary_view.json map2_$L.json unm2_$L.json $P > mapping2_$L.log 2>&1; cat mapping2_$L.log
  python3 $REC compare --recompute out_rec_$L/recompute.json --scorer out_arms_$L/stage2/summary_view.json --mapping map2_$L.json --report cmp2_$L.json > cmp2_$L.log 2>&1; echo "compare $L exit $?"; head -1 cmp2_$L.log | cut -c1-200
done
