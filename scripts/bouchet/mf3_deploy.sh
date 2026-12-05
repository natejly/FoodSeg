#!/bin/bash
# MF3D EASY-single: deploy a COMMITTED state of this repo to $S/mf3d/code_<sha8> (own directory) + the gitignored data the pipeline imports (as traincap_deploy.sh), plus results/mf3d/plan (the planner's files,
# which mf3_prep.sh copies to $S/mf3d/plan), then check that every file of `pipeline/` and `scripts/` that results/confirm/sealed/SEAL.json hashes is byte-identical in the deployed copy (sha256sum -c on the
# login node, no python there; as c2_deploy.sh): the generator / capture code that runs is the sealed run's.
#   bash scripts/bouchet/mf3_deploy.sh <commit>      (run from the repo root on the LOCAL machine; prints the code dir; the verification result is printed and written to $CODE/SEAL_VERIFY.txt)
set -euo pipefail
C=$(git rev-parse --short=8 "${1:?usage: mf3_deploy.sh <commit>}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
for f in plan.json assets_easy.jsonl rows.tsv ids.txt collision_links.tsv; do
  git cat-file -e "$C:results/mf3d/plan/$f" 2> /dev/null || { echo "REFUSED: results/mf3d/plan/$f is not in commit $C (commit the planner's files first)"; exit 1; }
done
for f in scripts/bouchet/mf3_scene.sbatch scripts/bouchet/mf3_final.sbatch scripts/bouchet/mf3_smoke.sbatch scripts/bouchet/mf3_prep.sh scripts/bouchet/mf3_submit.sh pipeline/eval/mf3cap.py; do
  git cat-file -e "$C:$f" 2> /dev/null || { echo "REFUSED: $f is not in commit $C"; exit 1; }
done
git archive "$C" pipeline scripts results/mf3d/plan | $SSH bouchet "mkdir -p $S/mf3d/logs && test ! -e $S/mf3d/code_$C && mkdir -p $S/mf3d/code_$C && tar -x -C $S/mf3d/code_$C && echo $C > $S/mf3d/code_$C/COMMIT && mkdir -p $S/mf3d/code_$C/data && cp -r $P/volseg/code_9e778e70/data/. $S/mf3d/code_$C/data/"
git show "$C:results/confirm/sealed/SEAL.json" | python3 -c '
import json, sys
f = json.load(sys.stdin)["files"]
for k in sorted(f):
    if f[k] and (k.startswith("pipeline/") or k.startswith("scripts/")):
        print(f"{f[k]}  {k}")
' | $SSH bouchet "cat > $S/mf3d/code_$C/SEAL_HASHES.txt"
$SSH bouchet "cd $S/mf3d/code_$C && n=\$(wc -l < SEAL_HASHES.txt) && if sha256sum -c --quiet SEAL_HASHES.txt > SEAL_VERIFY.txt 2>&1; then echo \"SEAL VERIFIED: \$n sealed files of pipeline/ and scripts/ are byte-identical in the deployed copy\" | tee -a SEAL_VERIFY.txt; else echo \"SEAL MISMATCH (see \$PWD/SEAL_VERIFY.txt)\"; head -5 SEAL_VERIFY.txt; exit 1; fi"
echo $S/mf3d/code_$C
