#!/bin/bash
# Deploy a commit of this repo for the real-session pipeline (track MAIN/realready) to $S/realready/code_<sha8>: a fresh directory on scratch, NOT under $S/frozen, and copy the gitignored data the pipeline
# needs from the volseg deploy (as frz_deploy.sh / fm_deploy.sh).  Idempotent: when the directory exists and its COMMIT file names the same commit, nothing is written.
#   bash scripts/bouchet/rs_deploy.sh [COMMIT]      (run from the repo root on the Linux machine; prints the code dir)
# The deployed tree is the committed tree: the frozen runner (pipeline/eval/frozen_*.py, pipeline/foodscan/), family M (famm_run.py) and the rs_* scripts come from one commit.
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH=${RS_SSH:-ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p}
if $SSH bouchet "test -f $S/realready/code_$C/COMMIT && test \"\$(cat $S/realready/code_$C/COMMIT)\" = $C"; then
  echo "already deployed" >&2
  echo "$S/realready/code_$C"
  exit 0
fi
git archive "$C" pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt | $SSH bouchet "mkdir -p $S/realready/logs && test ! -e $S/realready/code_$C && mkdir -p $S/realready/code_$C && tar -x -C $S/realready/code_$C && echo $C > $S/realready/code_$C/COMMIT && mkdir -p $S/realready/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/realready/code_$C/data/"
echo "$S/realready/code_$C"
