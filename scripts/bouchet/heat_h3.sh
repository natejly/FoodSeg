#!/bin/bash
# H3: solve the patch-graph labelling for every scene of a field dir, then run the real run_meal volume stage on the resulting labels (volseg_run --masks seg).
#   run ON the login node (only submits):  CODE=... VARIANT=H3_l1 KW='{"lam":1.0}' [SET=single|food] bash heat_h3.sh
#   SET=single: 25 scenes, "single food item" dump, baseline lift = $S/volseg/out/sam/B/segbench;  SET=food: 40 scenes, "food" dump, baseline = food_none.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; VARIANT=${VARIANT:?}; KW=${KW:-{\}}; SET=${SET:-single}
if [ "$SET" = single ]; then LIST=$P/volseg/lists/c1.txt; DUMP=$S/volseg/dump; LIFT=$S/volseg/out/sam/B/segbench
else LIST=$P/volseg/lists/all.txt; DUMP=$S/volseg/dump_food; LIFT=$S/volseg/out/food_none/B/segbench; fi
FIELD=$S/heat/field/$SET; SEGS=$S/heat/segs/$SET; OUT=$S/heat/out/$SET
mkdir -p $SEGS $OUT
export CODE SHARDED=1 MOD=eval.heat_h3
export ARGS="--heat $FIELD --lift-root $LIFT --out $SEGS --variant $VARIANT --scenes $LIST --kw '$KW'"
J1=$(sbatch --parsable --export=ALL --array=0-7 --job-name=heat_h3s_$VARIANT $CODE/scripts/bouchet/heat_run.sbatch)
export MOD=eval.volseg_run SHARDED=1
export ARGS="--list $LIST --out $OUT --rungs B --masks seg --dump $DUMP --seg-dir $SEGS/$VARIANT --tag $VARIANT"
J2=$(sbatch --parsable --export=ALL --array=0-7 --dependency=afterok:$J1 --job-name=heat_h3v_$VARIANT $CODE/scripts/bouchet/heat_run.sbatch)
echo "$(date -Is) H3 $VARIANT ($SET) submitted: solve $J1, volume $J2, kw $KW" >> $P/heat/STATUS.md
echo $J1 $J2
