#!/bin/bash
# Copy the repo (code, scripts, small data) to bouchet:$PROJ/demo_app/ for the demo app. Not sync.sh: this never touches $PROJ/pipeline etc.
#   scripts/bouchet/deploy_demo_app.sh
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
DEST=bouchet:/nfs/roberts/project/cpsc4900/cpsc4900_njl36/demo_app/
# the cluster copy has no .git: ship the commit as a REVISION file (foodscan.main._git_commit reads it)
REV=$(git -C "$ROOT" rev-parse HEAD)
if [ -n "$(git -C "$ROOT" status --porcelain)" ]; then REV="$REV-dirty"; fi
echo "$REV" > "$ROOT/REVISION"
rsync -a --delete --exclude .git --exclude .venv --exclude .claude --exclude .superpowers --exclude __pycache__ --exclude .pytest_cache \
  --exclude /results --exclude /capture-app --exclude /iamges --exclude '*.pdf' \
  --exclude /data/scans --exclude /data/sam3d_real --exclude /data/sam3d_real_more --exclude /data/sam3d_real_more30 \
  --exclude /data/metafood3d_point_cloud --exclude /data/datasets "$ROOT/" "$DEST"
echo "deployed to $DEST"
