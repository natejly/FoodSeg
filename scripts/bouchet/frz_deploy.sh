#!/bin/bash
# Deploy a commit of this repo for FROZEN-1 to $S/frozen/code_<sha8> (fresh dir; scratch) and copy the gitignored data the pipeline needs from the volseg deploy.
#   bash scripts/bouchet/frz_deploy.sh [COMMIT]      (run from the repo root; prints the code dir)
# Needs the committed files: pipeline/, scripts/, results/heat/names/frozen.json (the frozen A1 configuration), results/frozen/model_hashes.txt, docs/CONFIRM_PREREG.md, docs/FROZEN_CONFIG.md (hashed at sealing).
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt docs/CONFIRM_PREREG.md docs/FROZEN_CONFIG.md | $SSH bouchet "mkdir -p $S/frozen/logs && test ! -e $S/frozen/code_$C && mkdir -p $S/frozen/code_$C && tar -x -C $S/frozen/code_$C && echo $C > $S/frozen/code_$C/COMMIT && mkdir -p $S/frozen/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/frozen/code_$C/data/ && echo $S/frozen/code_$C > $S/frozen/CODE_DIR"
echo $S/frozen/code_$C
