#!/bin/bash
# Deploy a commit of this repo to $S/par/code_<sha8> (fresh dir; scratch, the project file quota is nearly full): the archive of pipeline/ and scripts/ plus the published lowring rows the gates read
# (results/lowring/dev/items.csv), and the gitignored data the pipeline needs, copied from the volseg deploy.  Modelled on scripts/bouchet/lowring_deploy.sh; every ssh call goes through the shared
# lock (par_lib.sh, amendment A1.9) and is short: the upload of the archive (about 10 MB) and the copy of data/ (about 8 MB locally) are two calls with their own timeouts.
#   bash scripts/bouchet/par_deploy.sh [COMMIT]      (the commit must contain the par_* files, A2 / A3 included (par_dual, par_posereal_1b); prints the code dir; a directory left by an interrupted upload has to be removed by hand: rm -rf <dir>)
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
. "$HERE/par_lib.sh"
cd "$HERE/../.."                                                  # git archive pathspecs are relative to the current directory: always the repo root (scripts/bouchet/../..)
C=$(git rev-parse --short=8 "${1:-HEAD}")
D=$S/par/code_$C
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
git archive --format=tar -o "$TMP/code.tar" "$C" pipeline scripts results/lowring/dev/items.csv
# 1. upload + extract (one call; the lock is held while the archive streams)
par_ssh_stdin "mkdir -p $S/par/logs && { test ! -e $D || { echo 'par_deploy: $D exists already (a deploy of this commit, or an interrupted one)' >&2; exit 1; }; } && mkdir -p $D && tar -x -C $D && echo $C > $D/COMMIT && test -s $D/COMMIT" 120 < "$TMP/code.tar"
# 2. the gitignored data (data/density, data/fndds, data/nutrition_local.csv, ...), as lowring_deploy.sh
par_ssh "mkdir -p $D/data && cp -r $P/volseg/code_9e778e70/data/. $D/data/ && test -f $D/results/lowring/dev/items.csv && test -f $D/pipeline/eval/par_posereal.py && test -f $D/pipeline/eval/par_posereal_1b.py && test -f $D/pipeline/eval/par_dual_agg.py && test -f $D/scripts/bouchet/par_dual.sbatch" 180
echo "$D"
