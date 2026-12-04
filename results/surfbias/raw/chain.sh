#!/bin/bash
cd /home/nate/data/foodseg_main/surfbias
L=/home/nate/data/foodseg/lists/local_all.txt
for arm in a_p70 oracle_s; do
  ./resume.sh $L $arm --arm $arm --rungs B,NP,P
  while pgrep -f "eval.surfbias_run" >/dev/null; do sleep 20; done
  echo "- $(date +%H:%M) arm $arm done (B,NP,P)" >> STATUS.md
done
