#!/bin/bash
# Stage 2c: the match table from the COMMITTED copy of the consistency files must equal match_check.md (reproducibility of the committed rows).
W=/home/nate/Thesis/.claude/worktrees/par-tracks
D=/home/nate/data/foodseg_par/posereal
cd $W/pipeline || exit 9
export PYTHONPATH=$W:$W/pipeline OMP_NUM_THREADS=2
nice -n 10 /home/nate/venvs/foodseg-cls/bin/python -m eval.par_posereal_agg cons --cons-root $W/results/par_posereal/tier23_rows/cons --out $D/fetch/match_check_repro.md > /dev/null
cmp $D/fetch/match_check_repro.md $W/results/par_posereal/match_check.md && echo "match_check.md reproduced byte for byte from results/par_posereal/tier23_rows/cons"
