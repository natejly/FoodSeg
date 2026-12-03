#!/bin/bash
# Deploy a commit to $S/sp2/code_<sha8> (scratch: the project file quota is full) + gitignored data from the volseg deploy.  bash scripts/bouchet/sp2_deploy.sh [COMMIT]
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts | $SSH bouchet "mkdir -p $S/sp2/logs $P/sp2 $S/sp2/code_$C && tar -x -C $S/sp2/code_$C && echo $C > $S/sp2/code_$C/COMMIT && mkdir -p $S/sp2/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/sp2/code_$C/data/"
echo $S/sp2/code_$C
