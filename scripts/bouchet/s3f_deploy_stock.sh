#!/bin/bash
# Deploy a COMMITTED state of this repo for the T6 stock captures of track MAIN/s3dfit (docs/S3D_FIT.md 0.12 (e)) to $S/s3dfit/code_<sha8> (a fresh directory on scratch), as scripts/bouchet/s3e_deploy_test.sh does for the
# earlier track: `git archive` of the committed state plus the gitignored data copied from the volseg deploy; `results/voldial/test` (the first TEST event's rows) is NOT extracted and the script checks that it is absent;
# `results/s3deasy` (which holds the second TEST event's inputs and scorer files) is not deployed at all: the stock harness does not read it.  The two documents that SEAL.json hashes come from the SEALED commit c07844f3.
#   bash scripts/bouchet/s3f_deploy_stock.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt results/confirm/sealed results/corrfit_real/real_cells.csv results/voldial results/splat/frozen_C.json results/s3dfit/inputs \
  | $SSH bouchet "mkdir -p $S/s3dfit/logs && test ! -e $S/s3dfit/code_$C && mkdir -p $S/s3dfit/code_$C && tar -x --exclude='results/voldial/test' -C $S/s3dfit/code_$C && rm -rf $S/s3dfit/code_$C/results/voldial/test && test ! -e $S/s3dfit/code_$C/results/voldial/test && echo $C > $S/s3dfit/code_$C/COMMIT && mkdir -p $S/s3dfit/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/s3dfit/code_$C/data/"
git archive c07844f3 docs/CONFIRM_PREREG.md docs/FROZEN_CONFIG.md | $SSH bouchet "tar -x -C $S/s3dfit/code_$C"
echo $S/s3dfit/code_$C
