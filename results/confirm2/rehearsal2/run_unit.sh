#!/bin/bash
# usage: run_unit.sh arms|rec A|B [TAG BOOT SEEDS BFAM S16]   (TAG full = the registered size: B 10000, 100 seeds, family 1000000)
KIND=$1; L=$2; TAG=${3:-full}; BOOT=${4:-10000}; SEEDS=${5:-100}; BFAM=${6:-1000000}; S16=${7:-100}
WT=/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes; W=/home/nate/data/foodseg_main/confirm2/rehearsal2
cd $WT; export PYTHONPATH=pipeline:. OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
PRIOR=results/fullplates/thin/prior_table.csv; FIRST=results/confirm/main/summary.json; HOLD=results/frozen2/hold_families.txt
SUF=""; [ "$TAG" = full ] || SUF="_$TAG"
if [ "$KIND" = arms ]; then
  O=$W/out_arms_$L$SUF; mkdir -p $O
  { echo "start $(date '+%F %T')"
    /usr/bin/time -v -o $W/time_identity_$L$SUF.txt python3 -m eval.c2_arms identity --allow-development-replay --roots $W/layouts/$L/roots_arms.json --out $O/identity --prior $PRIOR; echo "identity exit $?"
    /usr/bin/time -v -o $W/time_score_$L$SUF.txt python3 -m eval.c2_arms score --allow-development-replay --roots $W/layouts/$L/roots_arms.json --identity $O/identity --out $O/stage2 --prior $PRIOR --first-test $FIRST --hold-list $HOLD --boot $BOOT --seeds $SEEDS; echo "score exit $?"
    python3 -m eval.c2_arms tables --out $O/stage2; echo "tables exit $?"
    echo "end $(date '+%F %T')"; } > $O/unit.log 2>&1
else
  O=$W/out_rec_$L$SUF; mkdir -p $(dirname $O)
  { echo "start $(date '+%F %T')"
    /usr/bin/time -v -o $W/time_rec_$L$SUF.txt python3 pipeline/tools/c2_recompute.py compute --roots $W/layouts/$L/roots_rec.json --out $O --B $BOOT --B-family $BFAM --s16 $S16; echo "compute exit $?"
    echo "end $(date '+%F %T')"; } > $W/unit_rec_$L$SUF.log 2>&1
fi
