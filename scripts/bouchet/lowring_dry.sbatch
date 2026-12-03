#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --job-name=lowring_dry
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/lowring/logs/%x-%A_%a.out
# Low-ring study, CPU dry run of lowring_render.sbatch: for ONE DEV scene and every arm of $ARMS replay the stock sampler, check it reproduces the settled scene (and the stock camera for T0)
# and write the composed spec (arm camera path) to $OUT/<arm>/specs/<sid>/ with --settle-only: nothing is rendered.  Same env as lowring_render.sbatch (CODE, SCENES, ARMS, OUT).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; SCENES=${SCENES:?}; ARMS=${ARMS:?}; OUT=${OUT:-$S/lowring/dry}
K=${SLURM_ARRAY_TASK_ID:-0}
SID=$(sed -n "$((K + 1))p" "$SCENES"); [ -n "$SID" ] || { echo "no scene at index $K"; exit 2; }
N=${SID#s}
grep -qE "/${SID}\$" $P/volseg/lists/all.txt || { echo "REFUSED: $SID is not in the DEV-40 list"; exit 3; }
if [ "$N" -lt 902000 ]; then SEED=901; STOCK=$S/mf3dplate/pilot_v2; LAY="--mesh-items 2 4"
elif [ "$N" -lt 902045 ]; then SEED=902; STOCK=$S/segbench; LAY="--mesh-layout crowded --mesh-gap-mm 0.1 0.4 --mesh-plan $CODE/scripts/bouchet/segbench/plan.json"
else SEED=902; STOCK=$S/segbench; LAY="--mesh-margin-mm 7 --mesh-items 2 4"; fi
module load miniconda; source activate $P/envs/synth
cd $CODE/pipeline
rc=0
for ARM in $ARMS; do
  python -m synth.batch --assets $P/mf3dplate/assets_mf3d.jsonl --root $OUT/$ARM --n 1 --start $N --seed $SEED --spp 128 --views 24 --preset hard --physics mpm --mpm-time 2.0 \
    --collision-cache $S/mf3dplate/collision --online-dir $P/data/datasets/online --noise-profile iphone_v2 --mesh-only --mesh-dish alternate --mesh-scale 0.95 1.05 \
    --asset-rejects $P/mf3dplate/asset_rejects.json $LAY --no-amodal --max-attempts 1 --lowring $ARM --from-settled $STOCK --settle-only --blender $P/blender/blender-4.2.1-linux-x64 > $OUT/$ARM.$SID.log 2>&1 || rc=$?
  if [ -f $OUT/$ARM/specs/$SID/spec.json ] && [ ! -e $OUT/$ARM/failed/$SID.log ]; then echo "OK $SID $ARM"; else echo "FAIL $SID $ARM (see $OUT/$ARM/failed/$SID.log, $OUT/$ARM.$SID.log)"; rc=1; fi
done
exit $rc
