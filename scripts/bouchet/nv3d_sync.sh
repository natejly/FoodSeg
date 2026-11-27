#!/bin/bash
# Own code copy for the NV-3D benchmark: cpsc4900_njl36/pipeline_nv3d_eval/{pipeline,data,scripts} = local pipeline/ + small data files.
# rsync without --delete into a directory only this benchmark uses.
set -e
D=project_cpsc4900/cpsc4900_njl36/pipeline_nv3d_eval
ssh -o BatchMode=yes bouchet "mkdir -p $D/pipeline $D/data $D/scripts"
rsync -az --exclude='.venv' --exclude='__pycache__' --exclude='.pytest_cache' --exclude='*.pyc' pipeline/ bouchet:$D/pipeline/
rsync -az --exclude='*/' --include='*.csv' --include='*.json' --exclude='*' data/ bouchet:$D/data/
rsync -az data/fndds data/density bouchet:$D/data/
rsync -az scripts/bouchet/ bouchet:$D/scripts/
