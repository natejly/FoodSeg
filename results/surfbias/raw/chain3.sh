#!/bin/bash
cd /home/nate/data/foodseg_main/surfbias
for spec in "/home/nate/data/foodseg/lists/local_all.txt f2" "/home/nate/data/foodseg_main/surfbias/ng_train.txt ng2"; do
  set -- $spec
  ./resume.sh $1 $2 --rungs B,NP,P
  sleep 5
  while pgrep -f "eval.surfbias_run" >/dev/null; do sleep 20; done
  echo "- $(date +%H:%M) tag $2 done (B,NP,P)" >> STATUS.md
done
