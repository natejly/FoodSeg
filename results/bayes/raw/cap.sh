#!/bin/bash
# resumable capture: usage cap.sh LIST TAG [extra args of eval.bayes_capture]; 4 shards, nice 15
cd /home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/pipeline
export PYTHONPATH=$PWD:$PWD/.. TMPDIR=/tmp OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
LIST=$1; TAG=$2; shift 2
mkdir -p /home/nate/data/foodseg_main/bayes/logs
for s in 0 1 2 3; do
  setsid nohup nice -n 15 /home/nate/venvs/foodseg-cls/bin/python -u -m eval.bayes_capture --list $LIST --out /home/nate/data/foodseg_main/bayes/out --tag $TAG --shard $s --nshards 4 "$@" >> /home/nate/data/foodseg_main/bayes/logs/cap_${TAG}_$s.txt 2>&1 &
done
