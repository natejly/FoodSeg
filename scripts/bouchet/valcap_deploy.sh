#!/bin/bash
# VAL capture: deploy a COMMITTED state of this repo to $S/valcap/code_<sha8> (own directory; never $S/confirmcap or $S/frozen) and copy the gitignored data the pipeline imports.
#   bash scripts/bouchet/valcap_deploy.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts | $SSH bouchet "mkdir -p $S/valcap/logs && test ! -e $S/valcap/code_$C && mkdir -p $S/valcap/code_$C && tar -x -C $S/valcap/code_$C && echo $C > $S/valcap/code_$C/COMMIT && mkdir -p $S/valcap/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/valcap/code_$C/data/"
echo $S/valcap/code_$C
