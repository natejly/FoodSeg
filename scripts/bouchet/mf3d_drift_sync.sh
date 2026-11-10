#!/bin/bash
# Push the local pipeline/ (+ small data files) to the drift code copy. rsync without --delete; never touches pipeline/ on the cluster or sync.sh.
set -e
D=project_cpsc4900/cpsc4900_njl36/pipeline_drift
rsync -az --exclude='.venv' --exclude='__pycache__' --exclude='.pytest_cache' --exclude='*.pyc' pipeline/ bouchet:$D/pipeline/
