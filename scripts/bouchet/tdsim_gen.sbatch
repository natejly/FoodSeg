#!/bin/bash
#SBATCH --job-name=tdsim_gen
#SBATCH --account=cpsc4900
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/tdsim/logs/%x-%A_%a.out
# TrueDepth-vs-LiDAR paired scenes: the segb_gen.sbatch recipe (hard preset, MPM 2.0 s, 24 views, 128 spp, iphone_v2 LiDAR scan, --mesh-only) with
# --keep-raw (render-resolution depth, needed to re-finalize under the TrueDepth model) and --no-amodal (not needed here, ~270 s/scene saved).
#   env: CODE, IDS ("903000 903001 ..."; array index k -> k-th id), SEED (903), OUT (default $SCR/tdsim/gen), LAYOUT=crowded|sparse, GAP
#   submit: sbatch --partition=gpu_rtx6000,gpu_h100 --gpus=1 --array=0-5%6 --export=ALL,CODE=...,IDS="...",LAYOUT=sparse
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
SCR=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; SEED=${SEED:-903}; B=${SLURM_ARRAY_TASK_ID:-0}
read -r -a ID_ARR <<< "${IDS:?}"
START=${ID_ARR[$B]}
OUT=${OUT:-$SCR/tdsim/gen}
mkdir -p "$OUT"
export TMPDIR=/tmp/tdsimgen_${SLURM_JOB_ID}_${B}
mkdir -p "$TMPDIR"; trap "rm -rf $TMPDIR" EXIT; trap "exit 143" TERM
module load miniconda CUDA/12.8.0
source activate $PROJ/envs/synth
cd $CODE/pipeline
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true
if [ "${LAYOUT:-crowded}" = crowded ]; then
  LAY="--mesh-layout crowded --mesh-gap-mm ${GAP:-0.3 2.0} --mesh-plan $CODE/scripts/bouchet/segbench/plan.json"
else
  LAY="--mesh-margin-mm 7 --mesh-items 2 4"
fi
echo "code $(cat $CODE/COMMIT) id $START seed $SEED layout ${LAYOUT:-crowded} out $OUT host $(hostname)"
python -m synth.batch --assets $PROJ/mf3dplate/assets_mf3d.jsonl --root $OUT \
  --n 1 --start $START --seed $SEED --spp 128 --views 24 --preset hard --physics mpm --mpm-time 2.0 \
  --collision-cache $SCR/mf3dplate/collision --online-dir $PROJ/data/datasets/online \
  --noise-profile iphone_v2 --mesh-only --mesh-dish alternate --mesh-scale 0.95 1.05 --asset-rejects $PROJ/mf3dplate/asset_rejects.json \
  $LAY --keep-raw --no-amodal --blender $PROJ/blender/blender-4.2.1-linux-x64 ${EXTRA:-}
