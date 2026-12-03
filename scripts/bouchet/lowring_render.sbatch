#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --job-name=lowring_render
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/lowring/logs/%x-%A_%a.out
# Low-ring study (docs/LOW_RING.md): re-render ONE settled DEV scene (array index k -> k-th id of $SCENES) once per arm of $ARMS with the camera path of the arm
# (synth.batch --lowring ARM --from-settled <stock root>; the settled stock scene is reused, the physics is not re-run; amodal passes off).
#   env: CODE (deployed dir, scripts/bouchet/lowring_deploy.sh), SCENES (file, one scene id per line), ARMS (e.g. "T0 T2"), OUT (default $S/lowring/arms; arm k lands in $OUT/<arm>/{specs,scans}/<sid>)
#   submit: sbatch -p gpu_rtx6000,gpu_h100 --gpus=1 --nice=300 --array=0-5%6 --export=ALL scripts/bouchet/lowring_render.sbatch      (after `export CODE=... SCENES=... ARMS="T0 T2"`)
# Per-scene generator arguments are those of the stock generation (mf3dplate_gen_v2.sbatch for s901xxx; segb_gen.sbatch + segb_stage.sbatch for s902xxx: crowded + plan for id < 902045, sparse from 902045, gap 0.1 0.4).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; SCENES=${SCENES:?}; ARMS=${ARMS:?}; OUT=${OUT:-$S/lowring/arms}
K=${SLURM_ARRAY_TASK_ID:-0}
SID=$(sed -n "$((K + 1))p" "$SCENES")
[ -n "$SID" ] || { echo "no scene at index $K of $SCENES"; exit 2; }
N=${SID#s}
grep -qE "/${SID}\$" $P/volseg/lists/all.txt || { echo "REFUSED: $SID is not in the DEV-40 list (TEST scenes are never rendered)"; exit 3; }
if [ "$N" -lt 902000 ]; then
  SEED=901; STOCK=$S/mf3dplate/pilot_v2; LAY="--mesh-items 2 4"
elif [ "$N" -lt 902045 ]; then
  SEED=902; STOCK=$S/segbench; LAY="--mesh-layout crowded --mesh-gap-mm 0.1 0.4 --mesh-plan $CODE/scripts/bouchet/segbench/plan.json"
else
  SEED=902; STOCK=$S/segbench; LAY="--mesh-margin-mm 7 --mesh-items 2 4"
fi
export TMPDIR=/tmp/lowring_${SLURM_JOB_ID:-x}_${K}
mkdir -p "$TMPDIR" "$OUT"; trap "rm -rf $TMPDIR" EXIT; trap "exit 143" TERM
module load miniconda CUDA/12.8.0
source activate $P/envs/synth
cd $CODE/pipeline
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true
rc=0
for ARM in $ARMS; do
  echo "code $(cat $CODE/COMMIT) scene $SID arm $ARM seed $SEED stock $STOCK out $OUT/$ARM host $(hostname) $(date -Is)"
  python -m synth.batch --assets $P/mf3dplate/assets_mf3d.jsonl --root $OUT/$ARM \
    --n 1 --start $N --seed $SEED --spp 128 --views 24 --preset hard --physics mpm --mpm-time 2.0 \
    --collision-cache $S/mf3dplate/collision --online-dir $P/data/datasets/online \
    --noise-profile iphone_v2 --mesh-only --mesh-dish alternate --mesh-scale 0.95 1.05 --asset-rejects $P/mf3dplate/asset_rejects.json \
    $LAY --no-amodal --max-attempts 1 --lowring $ARM --from-settled $STOCK \
    --blender $P/blender/blender-4.2.1-linux-x64 || rc=$?
  [ -f $OUT/$ARM/scans/$SID/gt.json ] && echo "OK $SID $ARM" || { echo "MISSING $SID $ARM"; rc=1; }
done
exit $rc
