#!/bin/bash
# Deploy a COMMITTED state of this repo for the A11 read-outs (silhouette arms and SAM 3D arms; docs/REAL_SESSION_PREREG.md A11, track MAIN/realsession A11) to $S/realsession_a11/code_<sha8>: a fresh directory on scratch,
# the gitignored data copied from the volseg deploy exactly as rs_deploy.sh does.  Idempotent: when the directory exists and its COMMIT file names the same commit, nothing is written.
#   bash scripts/bouchet/rs_ss_deploy.sh [COMMIT]      (run from the repo root on the Linux machine; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH=${RS_SSH:-ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p}
if $SSH bouchet "test -f $S/realsession_a11/code_$C/COMMIT && test \"\$(cat $S/realsession_a11/code_$C/COMMIT)\" = $C"; then
  echo "already deployed" >&2
  echo "$S/realsession_a11/code_$C"
  exit 0
fi
git archive "$C" pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt results/voldial results/s3deasy/frozen_s3d.json \
  | $SSH bouchet "mkdir -p $S/realsession_a11/logs && test ! -e $S/realsession_a11/code_$C && mkdir -p $S/realsession_a11/code_$C && tar -x -C $S/realsession_a11/code_$C && echo $C > $S/realsession_a11/code_$C/COMMIT && mkdir -p $S/realsession_a11/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/realsession_a11/code_$C/data/"
echo "$S/realsession_a11/code_$C"
