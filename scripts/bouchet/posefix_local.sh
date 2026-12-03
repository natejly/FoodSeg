#!/bin/bash
# Local (no cluster) runner of the posefix study on the mirror /home/nate/data/foodseg (read only); writes under /home/nate/data/foodseg_main/posefix.
#   bash scripts/bouchet/posefix_local.sh MODULE "ARGS..." [NSHARDS=5]     e.g.  ... eval.posefix_harness "run --arm ident --list $L --out $WD/runs --dump $DUMP --no-learned"
# Runs NSHARDS processes (nice 15, 2 threads each; keep NSHARDS <= 5) with --shard i --nshards n appended; waits for all; env POSEFIX_REFIT / POSEFIX_REFIT_HALF / POSEFIX_ARMCACHE are inherited.
set -u
W=${W:-/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes}
WD=/home/nate/data/foodseg_main/posefix
MOD=$1; ARGS=$2; N=${3:-5}
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONPATH=$W:$W/pipeline
cd $W/pipeline
for ((i=0;i<N;i++)); do
  nice -n 15 /home/nate/venvs/foodseg-cls/bin/python -u -m $MOD $ARGS --shard $i --nshards $N > $WD/logs/$(echo $MOD | tr . _)_$(date +%H%M%S)_$i.log 2>&1 &
done
wait
echo "$(date -Is) posefix_local $MOD $ARGS done" >> $WD/STATUS_local.md
