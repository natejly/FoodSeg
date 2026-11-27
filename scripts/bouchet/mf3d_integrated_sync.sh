#!/bin/bash
# Fresh integrated code copy: cpsc4900_njl36/pipeline_integrated/{pipeline,data} = the whole local pipeline/ + the small data files
# (data/fndds, data/density, *.csv, demo_truth.json). Same layout as the repo so foodscan's DEFAULT_DATA_DIR (parents[2]/data) resolves
# to the copy's own data. rsync without --delete; never touches pipeline/ on the cluster, sync.sh or other copies.
set -e
D=project_cpsc4900/cpsc4900_njl36/pipeline_integrated
ssh -o BatchMode=yes bouchet "mkdir -p $D/pipeline $D/data"
rsync -az --exclude='.venv' --exclude='__pycache__' --exclude='.pytest_cache' --exclude='*.pyc' pipeline/ bouchet:$D/pipeline/
rsync -az --exclude='*/' --include='*.csv' --include='*.json' --exclude='*' data/ bouchet:$D/data/
rsync -az data/fndds data/density bouchet:$D/data/
ssh -o BatchMode=yes bouchet "ls $D/data; ls $D/data/fndds"
