#!/bin/bash
# CONFIRM-2: deploy a COMMITTED state of this repo to $S/seal2/code_<sha8> (own directory; never $S/nightgen2, $S/confirmcap, $S/frozen, $S/traincap) + the gitignored data the pipeline imports, then check that every file of
# `pipeline/` and `scripts/` that results/confirm/sealed/SEAL.json hashes is byte-identical in the deployed copy (sha256sum -c on the login node, no python there): the generator / capture code that runs is the sealed run's.
#   bash scripts/bouchet/c2_deploy.sh [COMMIT]      (run from the repo root; prints the code dir; the verification result is printed and written to $CODE/SEAL_VERIFY.txt)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:-HEAD}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
git archive "$C" pipeline scripts | $SSH bouchet "mkdir -p $S/seal2/logs && test ! -e $S/seal2/code_$C && mkdir -p $S/seal2/code_$C && tar -x -C $S/seal2/code_$C && echo $C > $S/seal2/code_$C/COMMIT && mkdir -p $S/seal2/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/seal2/code_$C/data/"
git show "$C:results/confirm/sealed/SEAL.json" | python3 -c '
import json, sys
f = json.load(sys.stdin)["files"]
for k in sorted(f):
    if f[k] and (k.startswith("pipeline/") or k.startswith("scripts/")):
        print(f"{f[k]}  {k}")
' | $SSH bouchet "cat > $S/seal2/code_$C/SEAL_HASHES.txt"
$SSH bouchet "cd $S/seal2/code_$C && n=\$(wc -l < SEAL_HASHES.txt) && if sha256sum -c --quiet SEAL_HASHES.txt > SEAL_VERIFY.txt 2>&1; then echo \"SEAL VERIFIED: \$n sealed files of pipeline/ and scripts/ are byte-identical in the deployed copy\" | tee -a SEAL_VERIFY.txt; else echo \"SEAL MISMATCH (see \$PWD/SEAL_VERIFY.txt)\"; head -5 SEAL_VERIFY.txt; exit 1; fi"
echo $S/seal2/code_$C
