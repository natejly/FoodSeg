#!/bin/bash
# Deploy a commit of this repo to $S/par/code_<sha8> (fresh dir; scratch, the project file quota is nearly full): the archive of pipeline/ and scripts/ plus the published lowring rows the gates read
# (results/lowring/dev/items.csv), and the gitignored data the pipeline needs, copied from the volseg deploy.  Modelled on scripts/bouchet/lowring_deploy.sh; every ssh call goes through the shared
# lock (par_lib.sh, amendment A1.9).
#   bash scripts/bouchet/par_deploy.sh [COMMIT]      (run from the repo root; the commit must contain the par_* files; prints the code dir)
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
. "$HERE/par_lib.sh"
C=$(git rev-parse --short=8 "${1:-HEAD}")
D=$S/par/code_$C
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
git archive --format=tar -o "$TMP/code.tar" "$C" pipeline scripts results/lowring/dev/items.csv
# 1. upload + extract (one call; the lock is held while the archive streams)
par_ssh_stdin "mkdir -p $S/par/logs && test ! -e $D && mkdir -p $D && tar -x -C $D && echo $C > $D/COMMIT && test -s $D/COMMIT" 300 < "$TMP/code.tar"
# 2. the gitignored data (data/density, data/fndds, data/nutrition_local.csv, ...), as lowring_deploy.sh
par_ssh "mkdir -p $D/data && cp -r $P/volseg/code_9e778e70/data/. $D/data/ && test -f $D/results/lowring/dev/items.csv && test -f $D/pipeline/eval/par_posereal.py" 600
echo "$D"
