#!/bin/bash
# Deploy a commit of this repo for family M to $S/famm/code_<sha8> (fresh dir; scratch; NOT under $S/frozen) and copy the gitignored data the pipeline needs from the volseg deploy (as frz_deploy.sh).
#   bash scripts/bouchet/fm_deploy.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt | $SSH bouchet "mkdir -p $S/famm/logs && test ! -e $S/famm/code_$C && mkdir -p $S/famm/code_$C && tar -x -C $S/famm/code_$C && echo $C > $S/famm/code_$C/COMMIT && mkdir -p $S/famm/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/famm/code_$C/data/"
echo $S/famm/code_$C
