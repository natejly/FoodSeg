#!/bin/bash
# Deploy a COMMITTED state of this repo for the SAM 3D runs of track MAIN/s3deasy (docs/S3D_EASY.md; development data, nothing sealed is touched) to $S/s3deasy/code_<sha8> (a fresh directory on scratch),
# exactly as scripts/bouchet/vd_deploy.sh does for the volume-dial runs: `git archive` of the committed state (uncommitted edits cannot enter) plus the gitignored data copied from the volseg deploy; the two documents
# that SEAL.json hashes come from the SEALED commit c07844f3.
#   bash scripts/bouchet/s3e_deploy.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt results/confirm/sealed results/corrfit_real/real_cells.csv results/voldial results/s3deasy results/splat/frozen_C.json \
  | $SSH bouchet "mkdir -p $S/s3deasy/logs && test ! -e $S/s3deasy/code_$C && mkdir -p $S/s3deasy/code_$C && tar -x -C $S/s3deasy/code_$C && echo $C > $S/s3deasy/code_$C/COMMIT && mkdir -p $S/s3deasy/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/s3deasy/code_$C/data/"
git archive c07844f3 docs/CONFIRM_PREREG.md docs/FROZEN_CONFIG.md | $SSH bouchet "tar -x -C $S/s3deasy/code_$C"
echo $S/s3deasy/code_$C
