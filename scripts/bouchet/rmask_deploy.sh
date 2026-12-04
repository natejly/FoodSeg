#!/bin/bash
# MAIN/realmask deploy: the pinned frozen-run code (git archive of COMMIT, default c9364d1c) + this track's own files from the working tree
# -> $S/realmask/code_<tag>; data/ copied from the volseg deploy as frz_deploy.sh does.   bash scripts/bouchet/rmask_deploy.sh TAG [COMMIT]   (from the repo root)
set -euo pipefail
TAG=${1:?tag}; C=$(git rev-parse --short=8 "${2:-c9364d1c}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
D=$S/realmask/code_$TAG
{ git archive "$C" pipeline scripts results/heat/names/frozen.json; } > /tmp/rmask_base.tar
tar cf /tmp/rmask_own.tar $(ls pipeline/eval/rmask_*.py scripts/bouchet/rmask_* 2>/dev/null)
cat /tmp/rmask_base.tar /tmp/rmask_own.tar | $SSH bouchet "rm -rf $D && mkdir -p $D $S/realmask/logs && tar -x -i -C $D && echo $C > $D/COMMIT && mkdir -p $D/data && cp -r $P/volseg/code_9e778e70/data/. $D/data/ && echo $D"
