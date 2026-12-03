#!/bin/bash
# Deploy a commit of this repo to $P/posefix/code_<sha8> (fresh dir) and copy the gitignored data the pipeline needs from the volseg deploy.
#   bash scripts/bouchet/posefix_deploy.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts | $SSH bouchet "test ! -e $P/posefix/code_$C && mkdir -p $P/posefix/code_$C && tar -x -C $P/posefix/code_$C && echo $C > $P/posefix/code_$C/COMMIT && mkdir -p $P/posefix/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $P/posefix/code_$C/data/"
echo $P/posefix/code_$C
