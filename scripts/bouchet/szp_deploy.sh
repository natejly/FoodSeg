#!/bin/bash
# Deploy a COMMITTED state of this repo for the size-policy runs (track MAIN/sizepolicy, docs/SIZE_POLICY.md; development data, nothing sealed is touched) to $S/sizepolicy/code_<sha8>
# (a fresh directory on scratch), as vfz_deploy.sh does: `git archive` of the committed state (uncommitted edits cannot enter) plus the gitignored data copied from the volseg deploy.
# The two documents that SEAL.json hashes (docs/CONFIRM_PREREG.md, docs/FROZEN_CONFIG.md) come from the SEALED commit c07844f3 so that `python -m eval.frozen_config verify` can check the whole
# sealed file list against this deployment.  Also shipped (small files the jobs read): the sealed scan lists, the published rows of the identity gate, the HOLD list.
#   bash scripts/bouchet/szp_deploy.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt results/confirm/sealed results/confirm/main/rows_items.csv results/confirm/main/rows_scenes.csv \
    results/frozen/val/rows_items.csv results/frozen/val/rows_scenes.csv results/lowring/dev/items.csv results/valcap/val_plates_both.txt results/valrep/val_plates_rep2_ok.txt \
    results/valrep/val_plates_rep3_ok.txt results/corrfit_real/real_cells.csv results/frozen2 \
  | $SSH bouchet "mkdir -p $S/sizepolicy/logs && test ! -e $S/sizepolicy/code_$C && mkdir -p $S/sizepolicy/code_$C && tar -x -C $S/sizepolicy/code_$C && echo $C > $S/sizepolicy/code_$C/COMMIT && mkdir -p $S/sizepolicy/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/sizepolicy/code_$C/data/"
git archive c07844f3 docs/CONFIRM_PREREG.md docs/FROZEN_CONFIG.md | $SSH bouchet "tar -x -C $S/sizepolicy/code_$C"
echo $S/sizepolicy/code_$C
