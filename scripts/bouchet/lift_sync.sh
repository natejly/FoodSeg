#!/bin/bash
# Own code copy for the lift work: cpsc4900_njl36/pipeline_lift/{pipeline,data}. rsync without --delete; never sync.sh.
set -e
D=project_cpsc4900/cpsc4900_njl36/pipeline_lift
ssh -o BatchMode=yes bouchet "mkdir -p $D/pipeline $D/data"
rsync -az --exclude='.venv' --exclude='__pycache__' --exclude='.pytest_cache' --exclude='*.pyc' pipeline/ bouchet:$D/pipeline/
rsync -az --exclude='*/' --include='*.csv' --include='*.json' --exclude='*' data/ bouchet:$D/data/
rsync -az data/fndds data/density bouchet:$D/data/
