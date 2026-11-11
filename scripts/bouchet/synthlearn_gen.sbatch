#!/bin/bash
#SBATCH --job-name=slgen
#SBATCH --account=cpsc4900
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthlearn/logs/%x-%A_%a.out
#
# Learned-estimator train-pool scenes: same generator / scan simulation as nvpilot_v3 / v4
# (synth.batch --preset hard --physics mpm, 24 views, spp 64), seed 2, scene index 2000 + 10*task.
# Fold of a block = hash rule in synth_learn/fold.py (train meshes for train fold, val meshes for val fold).
# Work stealing: the same array can be submitted on several partitions; a task atomically claims its block
# ($OUT/.claim/<block>, released on exit) and exits at once if the block is claimed or done ($OUT/.done/<block>).
#   sbatch --partition=gpu_rtx6000 --gpus=1 --array=0-59 scripts/synthlearn_gen.sbatch
# Env overrides: OUT (scratch root, default .../synthlearn/main), BASE (first index), PERTASK, SEED, FOLD (force), EXTRA.
# Restartable: batch.py skips scenes whose scans/<sid>/gt.json exists.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
SL=$PROJ/resume_synthlearn
OUT=${OUT:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthlearn/main}
BASE=${BASE:-2000}; PERTASK=${PERTASK:-10}; SEED=${SEED:-2}
B=$SLURM_ARRAY_TASK_ID
mkdir -p "$OUT/.claim" "$OUT/.done"
if [ -e "$OUT/.done/$B" ] || ! mkdir "$OUT/.claim/$B" 2>/dev/null; then echo "block $B done or claimed, exit"; exit 0; fi
export TMPDIR=/tmp/synthlearn_${SLURM_ARRAY_JOB_ID}_${B}
mkdir -p "$TMPDIR"
trap 'rm -rf "$TMPDIR"; rmdir "$OUT/.claim/$B" 2>/dev/null || true' EXIT
trap 'exit 143' TERM
module load miniconda CUDA/12.8.0
source activate $PROJ/envs/synth
cd $SL/pipeline_snapshot
FOLD=${FOLD:-$(python -m synth_learn.fold $B)}
START=$((BASE + B * PERTASK))
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
echo "task $B fold $FOLD start $START n $PERTASK seed $SEED out $OUT/$FOLD host $(hostname)"
mkdir -p "$OUT/$FOLD"
python -m synth.batch --assets $PROJ/data/synth/assets_nv.jsonl --root $OUT/$FOLD \
  --n $PERTASK --start $START --seed $SEED --spp 64 --views 24 --preset hard --physics mpm --mpm-time 1.0 \
  --split $FOLD --splits-json $PROJ/data/synth/splits_nv.json --collision-cache $SL/collision \
  --blender $PROJ/blender/blender-4.2.1-linux-x64 ${EXTRA:-}
# done only if every scene of the block has a gt.json
all=1; for i in $(seq $START $((START + PERTASK - 1))); do [ -e "$OUT/$FOLD/scans/s$(printf %06d $i)/gt.json" ] || all=0; done
[ $all = 1 ] && touch "$OUT/.done/$B" || echo "block $B incomplete (failed scenes, see $OUT/$FOLD/failed)"
