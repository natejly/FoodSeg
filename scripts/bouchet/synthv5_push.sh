#!/bin/bash
# Push a code snapshot for the v5 work to $PROJ/resume_synthv5/code (own dir; never touches the shared cluster copy / sync.sh).
# pipeline/ from the working tree, EXCEPT pipeline/foodscan which is taken from git HEAD (other sessions edit it concurrently).
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
R=bouchet:project_cpsc4900/cpsc4900_njl36/resume_synthv5/code
SSH="ssh -o BatchMode=yes"
rsync -a -e "$SSH" pipeline/ $R/pipeline/ --exclude __pycache__ --exclude '*.pyc' --exclude foodscan --exclude '.pytest_cache'
git archive HEAD pipeline/foodscan | $SSH bouchet 'cd ~/project_cpsc4900/cpsc4900_njl36/resume_synthv5/code && rm -rf pipeline/foodscan && tar -x'
# EXCEPTION: foodscan/volume.py from the working tree (uncommitted gate_mode / FOODSCAN_GRAVITY_GATE_MODE=shrink; default 'hard' is behaviour-identical to HEAD). HEAD has no 'shrink'.
rsync -a -e "$SSH" pipeline/foodscan/volume.py $R/pipeline/foodscan/volume.py
{ echo "commit $(git rev-parse HEAD)"; echo "foodscan from HEAD EXCEPT foodscan/volume.py from the working tree (gate_mode, opt-in shrink; sha256 $(shasum -a 256 pipeline/foodscan/volume.py | cut -c1-16)); everything else from the working tree at $(date -u +%FT%TZ)"; git status --short | head -40; } | $SSH bouchet 'cat > ~/project_cpsc4900/cpsc4900_njl36/resume_synthv5/code/SNAPSHOT.txt'
$SSH bouchet 'P=~/project_cpsc4900/cpsc4900_njl36; ln -sfn $P/data $P/resume_synthv5/code/data'   # foodscan reads data/density etc.
rsync -a -e "$SSH" scripts/bouchet/synthv5_*.sbatch bouchet:project_cpsc4900/cpsc4900_njl36/resume_synthv5/ 2>/dev/null || true
