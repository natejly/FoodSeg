#!/bin/bash
# Deploy the name3d code to the cluster scratch: git archive of the committed HEAD (pipeline/ + scripts/), gitignored data linked from project storage.
#   scripts/bouchet/name3d_sync.sh   -> prints the deployed CODE dir (also written to $S/name3d/CODE_DIR)
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
HERE=$(cd "$(dirname "$0")/../.." && pwd); cd $HERE
COMMIT=$(git rev-parse --short=8 HEAD)
CODE=$S/name3d/code_$COMMIT
$SSH bouchet "mkdir -p $CODE $S/name3d/logs"
git archive HEAD pipeline scripts | $SSH bouchet "tar -x -C $CODE"
$SSH bouchet "mkdir -p $CODE/data && ln -sfn $P/data/density $CODE/data/density && ln -sfn $P/data/fndds $CODE/data/fndds && ln -sfn $P/data/nutrition_local.csv $CODE/data/nutrition_local.csv \
  && echo $(git rev-parse HEAD) > $CODE/COMMIT && echo $CODE > $S/name3d/CODE_DIR"
echo $CODE
