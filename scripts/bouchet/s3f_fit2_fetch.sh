#!/bin/bash
# Fetch the outputs of one kind of job of RUN 2 of stage 2 of track MAIN/s3dfit (docs/S3D_FIT.md amendment A4, stage 2d) from $S/s3dfit/stage2/<kind>_run2/ to /home/nate/data/foodseg_main/s3dfit/stage2/<kind>_run2/ (outside git;
# NEVER run 1's local folders fits / gate / tests / mut), by ONE rsync over the allowed ssh form, and prints the count of files.  Also fetches STATUS_run2.log, the submission records run2_submitted_<kind>.json and the task
# logs of that kind (logs_run2) to .../logs_cluster_run2/.  A copy of s3f_fit_fetch.sh with the run-2 names.  Without the owner's master socket NO ssh call is made (exit code 3).
#   bash scripts/bouchet/s3f_fit2_fetch.sh KIND        (gate | tests | mut | fits)
set -euo pipefail
KIND=${1:?gate|tests|mut|fits}
case "$KIND" in gate|tests|mut|fits) ;; *) echo "KIND must be gate, tests, mut or fits" >&2; exit 2 ;; esac
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; W=${S3F_RUN2_LOCAL:-/home/nate/data/foodseg_main/s3dfit/stage2}      # S3F_RUN2_LOCAL: only the test of this script sets it
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
if [ "$(ls "$HOME/.ssh/cm" 2>/dev/null | wc -l)" -eq 0 ] || ! ssh -O check -o ControlPath="$HOME/.ssh/cm/%r@%h:%p" bouchet >/dev/null 2>&1; then
  echo "no ssh master socket (the owner has to log in): no ssh call was made" >&2; exit 3
fi
mkdir -p $W/${KIND}_run2 $W/logs_cluster_run2
rsync -a --partial --exclude='solidcache_local' -e "$SSH" bouchet:$S/s3dfit/stage2/${KIND}_run2/ $W/${KIND}_run2/
LOGKIND=$KIND; [ "$KIND" = mut ] && LOGKIND=mutants
SUBKIND=$KIND; [ "$KIND" = mut ] && SUBKIND=mutants
rsync -a --partial -e "$SSH" --include='STATUS_run2.log' --include="run2_submitted_${SUBKIND}.json" --include='logs_run2/' --include="logs_run2/s3f2_${LOGKIND}-*" --exclude='*' bouchet:$S/s3dfit/stage2/ $W/logs_cluster_run2/ || true
echo "fetched $(find $W/${KIND}_run2 -type f | wc -l) files to $W/${KIND}_run2"
