#!/bin/bash
# Rehearsal 2, full size, round 3: AFTER the repair of the recomputation (program sha256 e790b4de..., commit 05f2794f).  Layout A: recompute rerun in out_rec_A_r2fix; layout B: out_rec_B (already made by the repaired program).
# Steps: scorer view (done), mapping v2, compare, compare-rows on the RAW joined files (the repaired program handles NaN).  Output: map3_<L>.json, unm3_<L>.json, cmp3_<L>.json, cmprows3_<L>_<root>.json, finish3_summary.txt
W=/home/nate/data/foodseg_main/confirm2/rehearsal2; WT=/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes
cd $W; export PYTHONPATH=$WT/pipeline:$WT; REC=$WT/pipeline/tools/c2_recompute.py; : > finish3_summary.txt
echo "program sha256 now: $(sha256sum $REC | cut -c1-64)  ($(date '+%F %T'))" >> finish3_summary.txt
for L in A B; do
  D=out_rec_$L; [ $L = A ] && D=out_rec_A_r2fix
  P=""; [ $L = A ] && P=published; R="main v3b_nom"; [ $L = B ] && R="main rep2 rep3"
  [ -s $D/recompute.json ] || { echo "$L: $D/recompute.json missing" >> finish3_summary.txt; continue; }
  echo "$L: recompute.json program_sha256 = $(python3 -c "import json;print(json.load(open('$D/recompute.json'))['meta']['program_sha256'])")" >> finish3_summary.txt
  python3 make_mapping2.py $D/recompute.json out_arms_$L/stage2/summary_view.json map3_$L.json unm3_$L.json $P > mapping3_$L.log 2>&1; tail -1 mapping3_$L.log >> finish3_summary.txt
  python3 $REC compare --recompute $D/recompute.json --scorer out_arms_$L/stage2/summary_view.json --mapping map3_$L.json --report cmp3_$L.json > cmp3_$L.log 2>&1; echo "compare $L exit $?" >> finish3_summary.txt
  python3 diffs.py "LAYOUT $L (after the repair)" cmp3_$L.json >> finish3_summary.txt 2>&1
  for r in $R; do
    python3 $REC compare-rows --joined $D/joined_$r.csv --scorer-rows out_arms_$L/stage2/joined/items_$r.csv --mapping rowmap.json --report cmprows3_${L}_$r.json > cmprows3_${L}_$r.log 2>&1; echo "compare-rows $L $r exit $?" >> finish3_summary.txt
    python3 -c "import json;d=json.load(open('cmprows3_${L}_$r.json'));print('  ROWS $L/$r', json.dumps(d)[:1500])" >> finish3_summary.txt 2>&1
  done
done
echo "finished3 $(date '+%F %T')" >> finish3_summary.txt
