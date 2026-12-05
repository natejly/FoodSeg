#!/bin/bash
# Stage 2c, final aggregation: STATUS.md "NEXT: tiers 2 and 3 and the match check" step 6, exactly (code of the deploy commit 77c46cb5; --out is results/par_posereal of the work directory).
W=/home/nate/Thesis/.claude/worktrees/par-tracks
D=/home/nate/data/foodseg_par/posereal
cd $W/pipeline || exit 9
export PYTHONPATH=$W:$W/pipeline OMP_NUM_THREADS=2
S0=$(date +%s)
nice -n 10 /home/nate/venvs/foodseg-cls/bin/python -m eval.par_posereal_agg agg --runs $D/fetch/par_all/out --g1 $D/fetch/par_all/pre/g1.json --cons $D/fetch/par_all/cons --out $W/results/par_posereal > $D/fetch/agg_final_2c.stdout 2> $D/fetch/agg_final_2c.stderr
echo "exit=$? wall $(( $(date +%s) - S0 )) s" > $D/fetch/agg_final_2c.time
cat $D/fetch/agg_final_2c.time
