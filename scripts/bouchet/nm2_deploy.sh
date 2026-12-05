#!/bin/bash
# Deploy a COMMITTED state of this repo for the MAIN/namer2 runs (docs/NAMER2.md; development data, nothing sealed is touched) to $S/namer2/code_<sha8>: a NEW directory on scratch (the script
# fails if it exists), as szp_deploy.sh does: `git archive` of the committed state (uncommitted edits cannot enter) plus the gitignored data copied from the volseg deploy, COMMIT written.
# The two documents that SEAL.json hashes (docs/CONFIRM_PREREG.md, docs/FROZEN_CONFIG.md) come from the SEALED commit c07844f3 so that `python -m eval.frozen_config verify` can check the whole
# sealed file list against this deployment.  Also shipped (small files the jobs read): the sealed scan lists, the published rows of the identity gate (rows_items / rows_scenes of the sealed-main,
# validation and development runs) and the published summaries the collector's identity check compares with, the HOLD list.
#   bash scripts/bouchet/nm2_deploy.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
PATHS=(pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt results/confirm/sealed
       results/confirm/main/rows_items.csv results/confirm/main/rows_scenes.csv results/confirm/main/summary.json
       results/frozen/val/rows_items.csv results/frozen/val/rows_scenes.csv results/frozen/val/summary.json
       results/frozen/dev/rows_items.csv results/frozen/dev/rows_scenes.csv results/frozen/dev/summary.json
       results/lowring/dev/items.csv results/valcap/val_plates_both.txt results/valrep/val_plates_rep2_ok.txt results/valrep/val_plates_rep3_ok.txt
       results/corrfit_real/real_cells.csv results/frozen2)
NEED=(pipeline/eval/namer2_core.py pipeline/eval/namer2_open.py scripts/bouchet/nm2_gpu.sbatch scripts/bouchet/nm2_py.sbatch)      # the jobs of this track must be IN the commit
for f in "${PATHS[@]}" "${NEED[@]}"; do
  git cat-file -e "$C:$f" 2>/dev/null || { echo "nm2_deploy: $f is not in commit $C (commit it first; nothing was deployed)" >&2; exit 1; }
done
git archive "$C" "${PATHS[@]}" \
  | $SSH bouchet "mkdir -p $S/namer2/logs && { test ! -e $S/namer2/code_$C || { echo \"nm2_deploy: $S/namer2/code_$C already exists (a deployment is never overwritten)\" >&2; exit 1; }; } && mkdir -p $S/namer2/code_$C && tar -x -C $S/namer2/code_$C && echo $C > $S/namer2/code_$C/COMMIT && mkdir -p $S/namer2/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/namer2/code_$C/data/"
git archive c07844f3 docs/CONFIRM_PREREG.md docs/FROZEN_CONFIG.md | $SSH bouchet "tar -x -C $S/namer2/code_$C"
echo $S/namer2/code_$C
