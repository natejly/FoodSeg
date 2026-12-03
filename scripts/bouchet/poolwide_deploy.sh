#!/bin/bash
# poolwide: deploy pipeline/ + scripts/bouchet (HEAD) and the working-tree poolwide_* / ng2_* files to $S/poolwide/code_<TAG> (two ssh calls). usage: poolwide_deploy.sh TAG
set -e
TAG=${1:?tag}; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; D=$S/poolwide/code_$TAG
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p bouchet"
git archive HEAD pipeline scripts/bouchet | $SSH "mkdir -p $D && tar x -C $D"
tar cf - pipeline/eval/poolwide_*.py scripts/bouchet/poolwide_* scripts/bouchet/ng2_* 2>/dev/null | $SSH "tar x -C $D"
git rev-parse HEAD | $SSH "cat > $D/COMMIT"
echo $D
