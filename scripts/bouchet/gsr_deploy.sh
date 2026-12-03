#!/bin/bash
# gsrecon dev deploy: rsync the working tree's pipeline/ (no git archive: dev iterations on uncommitted code) to $S/gsr/code_<tag> and copy data/ from the posefix deploy.  bash gsr_deploy.sh TAG
set -euo pipefail
T=${1:?tag}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
$SSH bouchet "mkdir -p $S/gsr/code_$T $S/gsr/logs $P/gsr"
rsync -a --delete --exclude __pycache__ --exclude '*.pyc' -e "$SSH" pipeline scripts bouchet:$S/gsr/code_$T/
git rev-parse HEAD > /tmp/gsr_commit.txt
rsync -a -e "$SSH" /tmp/gsr_commit.txt bouchet:$S/gsr/code_$T/COMMIT
$SSH bouchet "test -d $S/gsr/code_$T/data || (mkdir -p $S/gsr/code_$T/data && cp -r $P/volseg/code_9e778e70/data/. $S/gsr/code_$T/data/)" 
echo $S/gsr/code_$T
