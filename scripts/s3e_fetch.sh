#!/bin/bash
# Fetch small files of track MAIN/s3deasy from the cluster scratch ($S/s3deasy/<dir>) into /home/nate/data/foodseg_main/s3deasy/<dir> through ONE ssh call (a piped tar; no scp).
#   bash scripts/s3e_fetch.sh <dir relative to $S/s3deasy> '<glob inside it>'
#   e.g.  bash scripts/s3e_fetch.sh stock/cells/EASY_T0_ip_B_sam_stock '*.json'      bash scripts/s3e_fetch.sh views/picks '*.json'      bash scripts/s3e_fetch.sh . 'DONE_* FAILED_* meshcheck_*.json STATUS.log JOBS.txt'
# Never fetch meshes, views or logs of whole directories this way: only the small result files.
set -euo pipefail
D=${1:?dir}; G=${2:?glob}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
L=/home/nate/data/foodseg_main/s3deasy/$D
mkdir -p "$L"
ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p bouchet "cd $S/s3deasy/$D && ls -d $G 2>/dev/null | tar -c -T -" | tar -x -C "$L"
echo "$(ls "$L" | wc -l) entries in $L"
