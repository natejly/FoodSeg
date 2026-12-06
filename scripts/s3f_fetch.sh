#!/bin/bash
# Fetch small files of track MAIN/s3dfit from the cluster scratch ($S/s3dfit/<dir>) into /home/nate/data/foodseg_main/s3dfit/<dir> through ONE ssh call (a piped tar; no scp).
#   bash scripts/s3f_fetch.sh <dir relative to $S/s3dfit> '<glob inside it>'
#   e.g.  bash scripts/s3f_fetch.sh ceil/align '*/*.json'      bash scripts/s3f_fetch.sh ceil/cells '*/*.json'      bash scripts/s3f_fetch.sh diag6/diag '*/*.json'      bash scripts/s3f_fetch.sh . 'STATUS.log'
# Never fetch the harness cell JSONs `stock/cells` (they hold truth columns) nor captures, meshes or logs of whole directories: only the small result files.
set -euo pipefail
D=${1:?dir}; G=${2:?glob}
case "$D" in *stock/cells*|stock/cells*) echo "refused: the harness cell JSONs hold truth columns" >&2; exit 2;; esac
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
L=/home/nate/data/foodseg_main/s3dfit/$D
mkdir -p "$L"
ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p bouchet "cd $S/s3dfit/$D && ls -d $G 2>/dev/null | tar -c -T -" | tar -x -C "$L"
echo "$(ls "$L" | wc -l) entries in $L"
