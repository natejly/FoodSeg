#!/bin/bash
# VAL repeat captures: deploy a COMMITTED state of this repo to $S/valrep/code_<sha8> (own directory; never $S/confirmcap, $S/frozen or $S/valcap) and copy the gitignored data the pipeline imports.
#   bash scripts/bouchet/vrep_deploy.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts | $SSH bouchet "mkdir -p $S/valrep/logs && test ! -e $S/valrep/code_$C && mkdir -p $S/valrep/code_$C && tar -x -C $S/valrep/code_$C && echo $C > $S/valrep/code_$C/COMMIT && mkdir -p $S/valrep/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/valrep/code_$C/data/"
echo $S/valrep/code_$C
