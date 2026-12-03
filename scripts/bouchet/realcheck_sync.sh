#!/bin/bash
# Deploy the realcheck code to the cluster scratch: git archive HEAD of pipeline/ + scripts/, overlaid with the working-tree realcheck files, gitignored data linked from project storage.
#   scripts/bouchet/realcheck_sync.sh   -> prints the deployed CODE dir (also $S/realcheck/code/CODE_DIR)
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
HERE=$(cd "$(dirname "$0")/../.." && pwd); cd $HERE
COMMIT=$(git rev-parse --short=8 HEAD)
CODE=$S/realcheck/code/$COMMIT-$(date +%H%M%S)
$SSH bouchet "mkdir -p $CODE $S/realcheck/logs $S/realcheck/out $P/realcheck"
git archive HEAD pipeline scripts | $SSH bouchet "tar -x -C $CODE"
tar -c pipeline/eval/realcheck_*.py pipeline/eval/posefix_arm_*.py pipeline/eval/posefix_harness.py pipeline/eval/cropname_*.py scripts/bouchet/realcheck_* | $SSH bouchet "tar -x -C $CODE"
$SSH bouchet "mkdir -p $CODE/data && ln -sfn $P/data/density $CODE/data/density && ln -sfn $P/data/fndds $CODE/data/fndds && ln -sfn $P/data/nutrition_local.csv $CODE/data/nutrition_local.csv \
  && echo $(git rev-parse HEAD) > $CODE/COMMIT && echo $CODE > $S/realcheck/code/CODE_DIR"
echo $CODE
