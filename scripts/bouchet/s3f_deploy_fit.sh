#!/bin/bash
# Deploy a COMMITTED state of this repo for the CPU jobs of stage 1a of track MAIN/s3dfit (the oracle ceilings and the extent diagnostics, docs/S3D_FIT.md 0.12) to $S/s3dfit/fit_<sha8> (a fresh directory on scratch):
# only `pipeline`, `scripts`, `results/s3dfit/inputs` and the T0 cells file of the earlier track.  No `results/voldial`, no `data/`, no sealed or TEST document: the oracle path reads none of them (the leak guard stops
# it if it did), so the tree is the proof that it does not need them.
#   bash scripts/bouchet/s3f_deploy_fit.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts results/s3dfit/inputs results/s3deasy/inputs/cells_stock_T0.tsv \
  | $SSH bouchet "mkdir -p $S/s3dfit/logs && test ! -e $S/s3dfit/fit_$C && mkdir -p $S/s3dfit/fit_$C && tar -x -C $S/s3dfit/fit_$C && echo $C > $S/s3dfit/fit_$C/COMMIT"
echo $S/s3dfit/fit_$C
