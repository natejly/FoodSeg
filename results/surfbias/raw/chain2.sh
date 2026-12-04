#!/bin/bash
cd /home/nate/data/foodseg_main/surfbias
while ! grep -q "oracle_s done" STATUS.md; do sleep 30; done
for spec in "/home/nate/data/foodseg/lists/local_all.txt f1" "/home/nate/data/foodseg_main/surfbias/ng_train.txt ng"; do
  set -- $spec
  ./resume.sh $1 $2 --rungs B,NP,P
  while pgrep -f "eval.surfbias_run" >/dev/null; do sleep 20; done
  echo "- $(date +%H:%M) tag $2 done (B,NP,P)" >> STATUS.md
done
