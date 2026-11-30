#!/bin/bash
# Fresh code dir on Bouchet from a COMMITTED tree (never sync.sh): scripts/dish/deploy.sh [rev]   -> prints the dir
set -euo pipefail
REV=$(git rev-parse --short ${1:-HEAD}); P='~/project_cpsc4900/cpsc4900_njl36'; D=$P/resume_dishsub/code_$REV
git archive $REV pipeline scripts data/density | ssh -o BatchMode=yes bouchet "mkdir -p $D && cd $D && tar x && echo $REV > COMMIT"
echo "code dir: $D (COMMIT $REV)"
