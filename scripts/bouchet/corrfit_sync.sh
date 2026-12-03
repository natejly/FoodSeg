#!/bin/bash
# Deploy the corrfit code to the cluster (scratch, to spare the project file quota): git archive HEAD of pipeline/ + scripts/, overlaid with the working-tree corrfit files
# (uncommitted ones included), gitignored data linked from project storage (data/density, data/fndds, data/nutrition_local.csv).  No checkpoint is needed (learned correction OFF).
#   scripts/bouchet/corrfit_sync.sh        -> prints the deployed CODE dir (also $S/corrfit/code/CODE_DIR)
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
HERE=$(cd "$(dirname "$0")/../.." && pwd); cd $HERE
COMMIT=$(git rev-parse --short=8 HEAD)
CODE=$S/corrfit/code/$COMMIT
$SSH bouchet "rm -rf $CODE && mkdir -p $CODE $S/corrfit/logs $S/corrfit/lists $S/corrfit/out $P/corrfit"
git archive HEAD pipeline scripts | $SSH bouchet "tar -x -C $CODE"
tar -c pipeline/eval/corrfit_*.py pipeline/tests/test_corrfit_*.py scripts/bouchet/corrfit_* | $SSH bouchet "tar -x -C $CODE"
$SSH bouchet "mkdir -p $CODE/data && ln -sfn $P/data/density $CODE/data/density && ln -sfn $P/data/fndds $CODE/data/fndds && ln -sfn $P/data/nutrition_local.csv $CODE/data/nutrition_local.csv \
  && echo $(git rev-parse HEAD) > $CODE/COMMIT && echo $CODE > $S/corrfit/code/CODE_DIR && chmod +x $CODE/scripts/bouchet/corrfit_*.sh"
echo $CODE
