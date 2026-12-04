#!/bin/bash
# Deploy a COMMITTED state of this repo to $S/confirmcap/code_<sha8> (fresh dir on scratch; the project file quota is nearly full) and copy the gitignored data the pipeline imports from the volseg deploy.
#   bash scripts/bouchet/confirmcap_deploy.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts | $SSH bouchet "mkdir -p $S/confirmcap/logs && test ! -e $S/confirmcap/code_$C && mkdir -p $S/confirmcap/code_$C && tar -x -C $S/confirmcap/code_$C && echo $C > $S/confirmcap/code_$C/COMMIT && mkdir -p $S/confirmcap/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/confirmcap/code_$C/data/"
echo $S/confirmcap/code_$C
