#!/bin/bash
# resumable: eval.surfbias_run skips (scene, rung) whose JSON exists.  usage: resume.sh LIST TAG [extra args]
cd /home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/pipeline
export PYTHONPATH=$PWD:$PWD/.. TMPDIR=/tmp OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
LIST=$1; TAG=$2; shift 2
for s in 0 1 2 3 4; do
  setsid nohup nice -n 15 /home/nate/venvs/foodseg-cls/bin/python -u -m eval.surfbias_run --list $LIST --out /home/nate/data/foodseg_main/surfbias/out --tag $TAG --shard $s --nshards 5 "$@" >> /home/nate/data/foodseg_main/surfbias/log_${TAG}_$s.txt 2>&1 &
done
