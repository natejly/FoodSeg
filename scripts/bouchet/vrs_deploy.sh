#!/bin/bash
# Deploy a commit of this repo for the VAL REPEAT pipeline runs (track MAIN/valrep, development set, NOT sealed) to $S/valrep/pcode_<sha8> (fresh dir; scratch; NOT under $S/frozen), as vfz_deploy.sh does for the
# existing capture: `git archive` of the committed state (uncommitted edits cannot enter), the gitignored data copied from the volseg deploy.  The two documents that SEAL.json hashes (docs/CONFIRM_PREREG.md,
# docs/FROZEN_CONFIG.md) are taken from the SEALED commit c07844f3, so that `python -m eval.frozen_config verify` can check the whole sealed file list against this deployment (the first job of the chain does;
# the frozen runner and scorer are used UNCHANGED).
#   bash scripts/bouchet/vrs_deploy.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
D=$S/valrep/pcode_$C
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt | $SSH bouchet "mkdir -p $S/valrep/pipe/logs && test ! -e $D && mkdir -p $D && tar -x -C $D && echo $C > $D/COMMIT && mkdir -p $D/data && cp -r $P/volseg/code_9e778e70/data/. $D/data/"
git archive c07844f3 docs/CONFIRM_PREREG.md docs/FROZEN_CONFIG.md | $SSH bouchet "tar -x -C $D"
echo $D
