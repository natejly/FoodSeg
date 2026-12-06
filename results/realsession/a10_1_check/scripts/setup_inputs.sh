#!/bin/bash
# Copies the inputs of the checks into $R/inputs (committed files read from MAIN's HEAD with git archive, so that another worker's edits of the worktree cannot change them;
# the two driver-written files outside git from MAIN's scratch of the A10 check), and records their sha256.
. "$(dirname "$0")/env.sh"
set -e
mkdir -p $R/inputs
cd $M
HEADC=$(git rev-parse HEAD)
git archive HEAD results/realsession/a8_rehearsal/three_volumes.csv data/real_session/sample2/items.csv results/realsession/a3_tv_rehearsal/fetch results/realsession/a9_rehearsal/support_items.csv \
    results/realsession/a10_check/step4_B3 | tar -x -C $R/inputs
mkdir -p $R/inputs/driver_a3 $R/inputs/sess_a9/out/results
cp /home/nate/data/foodseg_main/a3/tv_rehearsal/out/results/per_item_all.csv $R/inputs/driver_a3/per_item_all.csv
S=/home/nate/data/foodseg_main/par_rerun/a10_work/sess_a9
cp $S/items.csv $R/inputs/sess_a9/items.csv
cp $S/out/results/three_volumes.csv $S/out/results/per_item_all.csv $R/inputs/sess_a9/out/results/
chmod -R a-w $R/inputs
{
echo "inputs of the A10.1 checks; committed files read from MAIN HEAD $HEADC (git archive); driver files copied from MAIN's scratch of the A10 check"
cd $R/inputs && find . -type f | sort | while read f; do printf '%s  %s\n' "$(sha256sum "$f" | cut -d' ' -f1)" "$f"; done
} > $CK/inputs_sha256.txt
cat $CK/inputs_sha256.txt | cut -c1-200 | head -40
