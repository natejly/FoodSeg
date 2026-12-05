#!/bin/bash
# Deploy a commit of this repo for the TRAIN DEV frozen-arms run (track MAIN/traindev, development set, NOT sealed; docs/TRAIN_DEV.md section 6) to $S/trainfz/code_<sha8> (fresh dir; scratch; NOT under $S/frozen),
# as vfz_deploy.sh does for the validation set: `git archive` of the committed state (uncommitted edits cannot enter), the gitignored data copied from the volseg deploy.  The two documents that SEAL.json hashes
# (docs/CONFIRM_PREREG.md, docs/FROZEN_CONFIG.md) are taken from the SEALED commit c07844f3 (appendix A of the pre-registration was filled after the seal), so that `python -m eval.frozen_config verify` can check the
# whole sealed file list against this deployment (the first job of the chain does; the frozen runner and scorer are used UNCHANGED).  The sealed-file list `$S/trainfz/sealed_files.json` (the `files` of SEAL.json)
# is copied once from the validation run's ($S/valdev/sealed_files.json).
#   bash scripts/bouchet/tfz_deploy.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
D=$S/trainfz/code_$C
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt | $SSH bouchet "mkdir -p $S/trainfz/logs && test ! -e $D && mkdir -p $D && tar -x -C $D && echo $C > $D/COMMIT && mkdir -p $D/data && cp -r $P/volseg/code_9e778e70/data/. $D/data/"
git archive c07844f3 docs/CONFIRM_PREREG.md docs/FROZEN_CONFIG.md | $SSH bouchet "tar -x -C $D"
$SSH bouchet "test -s $S/trainfz/sealed_files.json || cp $S/valdev/sealed_files.json $S/trainfz/sealed_files.json; test -s $S/trainfz/sealed_files.json"
echo $D
