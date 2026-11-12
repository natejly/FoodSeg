#!/bin/bash
#SBATCH --job-name=rlgen
#SBATCH --account=cpsc4900
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_rmlearn/logs/%x-%A_%a.out
# FRESH held-out plated scenes: seed 3, scene indices 3000+ (nothing used these; v3 seed 0 / 0-299, v4 seed 1 / 1000-1079, train pool seed 2 / 2000-2599).
# Food meshes only from the TEST pool (blocks 0-5 = scenes 3000-3059, --split test) or the NOVEL pool (blocks 6-8 = 3060-3089, --split novel); never train/val meshes.
# Same generator / scan simulation as v3, v4 and the training pool (synth.batch --preset hard --physics mpm, 24 views, spp 64).
#   sbatch --partition=gpu_rtx6000 --gpus=1 --array=0-8 scripts/bouchet/runmeal_learned_gen.sbatch      (work stealing: the same array may sit on several partitions)
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=$PROJ/resume_rmlearn/code
OUT=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/rmlearn/fresh
B=$SLURM_ARRAY_TASK_ID; PERTASK=10; SEED=3; BASE=3000
mkdir -p "$OUT/.claim" "$OUT/.done"
if [ -e "$OUT/.done/$B" ] || ! mkdir "$OUT/.claim/$B" 2>/dev/null; then echo "block $B done or claimed, exit"; exit 0; fi
export TMPDIR=/tmp/rlgen_${SLURM_ARRAY_JOB_ID}_${B}
mkdir -p "$TMPDIR"
trap 'rm -rf "$TMPDIR"; rmdir "$OUT/.claim/$B" 2>/dev/null || true' EXIT
trap 'exit 143' TERM
module load miniconda CUDA/12.8.0
source activate $PROJ/envs/synth
cd $CODE/pipeline
if [ "$B" -lt 6 ]; then SPLIT=test; else SPLIT=novel; fi
START=$((BASE + B * PERTASK))
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
echo "task $B split $SPLIT start $START n $PERTASK seed $SEED out $OUT/$SPLIT host $(hostname)"
mkdir -p "$OUT/$SPLIT"
[ -d $OUT/collision ] || cp -r $PROJ/resume_synthlearn/collision $OUT/collision
python -m synth.batch --assets $PROJ/data/synth/assets_nv.jsonl --root $OUT/$SPLIT \
  --n $PERTASK --start $START --seed $SEED --spp 64 --views 24 --preset hard --physics mpm --mpm-time 1.0 \
  --split $SPLIT --splits-json $PROJ/data/synth/splits_nv.json --collision-cache $OUT/collision \
  --blender $PROJ/blender/blender-4.2.1-linux-x64 ${EXTRA:-}
all=1; for i in $(seq $START $((START + PERTASK - 1))); do [ -e "$OUT/$SPLIT/scans/s$(printf %06d $i)/gt.json" ] || all=0; done
[ $all = 1 ] && touch "$OUT/.done/$B" || echo "block $B incomplete (failed scenes, see $OUT/$SPLIT/failed)"
