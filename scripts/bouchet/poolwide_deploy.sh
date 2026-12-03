#!/bin/bash
# poolwide: deploy pipeline/ + scripts/bouchet (HEAD) and the working-tree poolwide_* files to $S/poolwide/code_<TAG>. usage: poolwide_deploy.sh TAG
set -e
TAG=${1:?tag}; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; D=$S/poolwide/code_$TAG
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p bouchet"
git archive HEAD pipeline scripts/bouchet | $SSH "mkdir -p $D && tar x -C $D"
for f in pipeline/eval/poolwide_*.py scripts/bouchet/poolwide_*.sbatch scripts/bouchet/poolwide_*.py; do
  scp -q -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p $f bouchet:$D/$f
done
echo $D
