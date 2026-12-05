#!/bin/bash
# Deploy a COMMITTED state of this repo for the CPU fits of track MAIN/s3deasy (docs/S3D_EASY.md 0.10) to $S/s3deasy/fit_<sha8> (a fresh directory on scratch): only `pipeline`, `scripts` and `results/s3deasy` (the cells
# file and the committed inputs), 18 MB.  No `results/voldial`, no `data/`, no sealed document: the fit path reads none of them (the leak guard would stop it if it did), so the tree is the proof that it does not need them.
#   bash scripts/bouchet/s3e_deploy_fit.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts results/s3deasy \
  | $SSH bouchet "mkdir -p $S/s3deasy/logs && test ! -e $S/s3deasy/fit_$C && mkdir -p $S/s3deasy/fit_$C && tar -x -C $S/s3deasy/fit_$C && echo $C > $S/s3deasy/fit_$C/COMMIT"
echo $S/s3deasy/fit_$C
