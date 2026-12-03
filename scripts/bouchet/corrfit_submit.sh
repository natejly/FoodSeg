#!/bin/bash
# Run ON the cluster login node (no python): regenerate the accepted-scene list from the nightgen manifest, clear stale claims (only if no corrfit_run job is queued / running),
# and submit the resumable array.  Scenes that already have an output file are skipped by the workers, so re-running this after nightgen added scenes only does the new ones.
#   CODE=<deployed tree> [OPTS="--poses gt"] [LIMIT=1] [ARRAY=0-7] bash corrfit_submit.sh
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:-$(cat $S/corrfit/code/CODE_DIR)}; OUT=${OUT:-$S/corrfit/out}; LIST=${LIST:-$S/corrfit/lists/scenes.txt}
mkdir -p $S/corrfit/lists $S/corrfit/logs $OUT $P/corrfit
grep '"status": "accepted"' $P/nightgen/manifest.jsonl | grep -o '^{"scene": "s[0-9]*"' | grep -o '"s[0-9]*"' | tr -d '"' | sort -u > $LIST.tmp
if [ -n "${LIMIT:-}" ]; then head -n $LIMIT $LIST.tmp > $LIST.tmp2 && mv $LIST.tmp2 $LIST.tmp; fi
mv $LIST.tmp $LIST
echo "scene list $LIST: $(wc -l < $LIST) scenes"
if [ -z "$(squeue -u $USER -h -n corrfit_run)" ]; then rm -rf $OUT/claims; fi
export CODE LIST OUT OPTS=${OPTS:-}
sbatch --export=ALL --array=${ARRAY:-0-7} $CODE/scripts/bouchet/corrfit_run.sbatch
