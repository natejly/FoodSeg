#!/bin/bash
# Deploy a commit of this repo for the VAL DEV run (track MAIN/valdev, development set, NOT sealed) to $S/valdev/code_<sha8> (fresh dir; scratch; NOT under $S/frozen), as frz_deploy.sh does:
# `git archive` of the committed state (uncommitted edits cannot enter), the gitignored data copied from the volseg deploy.  The two documents that SEAL.json hashes (docs/CONFIRM_PREREG.md,
# docs/FROZEN_CONFIG.md) are taken from the SEALED commit c07844f3 (appendix A of the pre-registration was filled after the seal), so that `python -m eval.frozen_config verify` can check the whole
# sealed file list against this deployment (the frozen runner and scorer are used UNCHANGED).
#   bash scripts/bouchet/vfz_deploy.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt | $SSH bouchet "mkdir -p $S/valdev/logs && test ! -e $S/valdev/code_$C && mkdir -p $S/valdev/code_$C && tar -x -C $S/valdev/code_$C && echo $C > $S/valdev/code_$C/COMMIT && mkdir -p $S/valdev/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/valdev/code_$C/data/"
git archive c07844f3 docs/CONFIRM_PREREG.md docs/FROZEN_CONFIG.md | $SSH bouchet "tar -x -C $S/valdev/code_$C"
echo $S/valdev/code_$C
