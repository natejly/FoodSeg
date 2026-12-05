#!/bin/bash
# Deploy a COMMITTED state of this repo for the volume-dial runs (track MAIN/voldial, docs/VOL_DIAL.md; development data, nothing sealed is touched) to $S/voldial/code_<sha8> (a fresh directory on scratch),
# as szp_deploy.sh does: `git archive` of the committed state (uncommitted edits cannot enter) plus the gitignored data copied from the volseg deploy.  The two documents that SEAL.json hashes
# (docs/CONFIRM_PREREG.md, docs/FROZEN_CONFIG.md) come from the SEALED commit c07844f3 so that `python -m eval.frozen_config verify` can check the whole sealed file list against this deployment.
#   bash scripts/bouchet/vd_deploy.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt results/confirm/sealed results/corrfit_real/real_cells.csv results/voldial \
  | $SSH bouchet "mkdir -p $S/voldial/logs && test ! -e $S/voldial/code_$C && mkdir -p $S/voldial/code_$C && tar -x -C $S/voldial/code_$C && echo $C > $S/voldial/code_$C/COMMIT && mkdir -p $S/voldial/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/voldial/code_$C/data/"
git archive c07844f3 docs/CONFIRM_PREREG.md docs/FROZEN_CONFIG.md | $SSH bouchet "tar -x -C $S/voldial/code_$C"
echo $S/voldial/code_$C
