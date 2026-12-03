#!/bin/bash
# Deploy a commit of this repo to $S/lowring/code_<sha8> (fresh dir; scratch, the project file quota is nearly full) and copy the gitignored data the pipeline needs from the volseg deploy.
#   bash scripts/bouchet/lowring_deploy.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts | $SSH bouchet "mkdir -p $S/lowring/logs && test ! -e $S/lowring/code_$C && mkdir -p $S/lowring/code_$C && tar -x -C $S/lowring/code_$C && echo $C > $S/lowring/code_$C/COMMIT && mkdir -p $S/lowring/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/lowring/code_$C/data/"
echo $S/lowring/code_$C
