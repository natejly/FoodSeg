#!/bin/bash
# TRAIN capture (docs/TRAIN_DEV.md): deploy a COMMITTED state of this repo to $S/traincap/code_<sha8> (own directory; never $S/confirmcap, $S/frozen, $S/valcap or $S/nightgen2) and copy the gitignored data the pipeline imports.
#   bash scripts/bouchet/traincap_deploy.sh [COMMIT]      (run from the repo root; prints the code dir)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts | $SSH bouchet "mkdir -p $S/traincap/logs && test ! -e $S/traincap/code_$C && mkdir -p $S/traincap/code_$C && tar -x -C $S/traincap/code_$C && echo $C > $S/traincap/code_$C/COMMIT && mkdir -p $S/traincap/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/traincap/code_$C/data/"
echo $S/traincap/code_$C
