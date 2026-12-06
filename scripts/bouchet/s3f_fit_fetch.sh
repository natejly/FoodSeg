#!/bin/bash
# Fetch the outputs of one kind of stage-2 job of track MAIN/s3dfit (docs/S3D_FIT.md A3.1) from $S/s3dfit/stage2/<kind>/ to /home/nate/data/foodseg_main/s3dfit/stage2/<kind>/ (outside git; the layout is the one the local runs
# write, so `scripts/s3f_run_local.sh q6-tables | vsil-rows | gates | rows` read it unchanged), by ONE rsync over the allowed ssh form, and prints the count of files.  Also fetches STATUS.log and the task logs of that kind.
#   bash scripts/bouchet/s3f_fit_fetch.sh KIND        (gate | vsil | q6 | fits | tests | mut)
set -euo pipefail
KIND=${1:?gate|vsil|q6|fits|tests|mut}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; W=/home/nate/data/foodseg_main/s3dfit/stage2
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
mkdir -p $W/$KIND $W/logs_cluster
rsync -a --partial --exclude='solidcache_local' -e "$SSH" bouchet:$S/s3dfit/stage2/$KIND/ $W/$KIND/
LOGKIND=$KIND; [ "$KIND" = mut ] && LOGKIND=mutants
rsync -a --partial -e "$SSH" --include='STATUS.log' --include='logs/' --include="logs/s3f_${LOGKIND}-*" --exclude='*' bouchet:$S/s3dfit/stage2/ $W/logs_cluster/ || true
echo "fetched $(find $W/$KIND -type f | wc -l) files to $W/$KIND"
