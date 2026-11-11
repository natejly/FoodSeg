#!/bin/bash
# Push my NEW files (pipeline/sam3d_fuse, pipeline/eval/s3dfuse_*, scripts/bouchet/s3dfuse_*) into my cluster snapshot. Never touches anything else.
set -e
cd "$(dirname "$0")/../.."
R=bouchet:/home/cpsc4900_njl36/project_cpsc4900/cpsc4900_njl36/resume_s3dfuse/code
rsync -a --exclude __pycache__ --exclude .pytest_cache pipeline/sam3d_fuse "$R/pipeline/"
rsync -a pipeline/eval/s3dfuse_*.py "$R/pipeline/eval/"
rsync -a scripts/bouchet/s3dfuse_* "$R/scripts/bouchet/"
echo synced
