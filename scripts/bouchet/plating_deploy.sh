#!/bin/bash
# Deploy a commit to $S/plating/code_<sha8> (scratch: the project file quota is nearly full) and copy the gitignored data the volume pipeline needs.
#   bash scripts/bouchet/plating_deploy.sh [COMMIT]      (from the repo root; prints the code dir; needs Nate's ssh control master)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts | $SSH bouchet "test ! -e $S/plating/code_$C && mkdir -p $S/plating/code_$C && tar -x -C $S/plating/code_$C && echo $C > $S/plating/code_$C/COMMIT && mkdir -p $S/plating/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/plating/code_$C/data/"
echo $S/plating/code_$C
