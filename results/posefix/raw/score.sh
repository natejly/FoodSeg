#!/bin/bash
# usage: score.sh OUTDIR label=dir[:rung[:var]] ...   (adds B, P, NP from the stored mirror runs)
W=/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes; M=/home/nate/data/foodseg/mirror/volseg
OUT=$1; shift
ARGS=""; for a in "$@"; do ARGS="$ARGS --arm $a"; done
cd $W/pipeline && OMP_NUM_THREADS=2 PYTHONPATH=$W:$W/pipeline nice -n 15 /home/nate/venvs/foodseg-cls/bin/python -m eval.posefix_harness score $ARGS --arm P=$M/out/sam:P:raw --gtinfo $M/gtinfo.json --scenes /home/nate/data/foodseg/lists/local_c1.txt --out $OUT --stored $M/out --boot 2000
