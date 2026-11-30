#!/bin/bash
#SBATCH --job-name=v7gen
#SBATCH --account=cpsc4900
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/v7/logs/%x-%A_%a.out
# v7 held-out set (tag v7h) = the v6 recipe (synthv6_gen.sbatch) with SEED=7, indices 8000-8119, SPLIT=novel. Spec: results/v7/V7_PREREG.md. Generation only, nothing is opened.
#   env: SPLIT=novel START=8000 N=10 SEED=7  --array=0-11 (12 tasks x 10 scenes); code dir $PROJ/v7/code has a COMMIT file.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=$PROJ/v7/code
SPLIT=${SPLIT:?}; N=${N:-10}; SEED=${SEED:-7}; B=${SLURM_ARRAY_TASK_ID:-0}
START=$(( ${START:?} + B * N ))
OUT=${OUT:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthv7/heldout}
mkdir -p "$PROJ/v7/logs" "$OUT"
export TMPDIR=/tmp/v7gen_${SLURM_JOB_ID}
mkdir -p "$TMPDIR"; trap 'rm -rf "$TMPDIR"' EXIT; trap 'exit 143' TERM
module load miniconda CUDA/12.8.0
source activate $PROJ/envs/synth
cd $CODE/pipeline
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true
echo "code $(cat $CODE/COMMIT) split $SPLIT start $START n $N seed $SEED out $OUT host $(hostname)"
COL=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthv7/collision
[ -d $COL ] || { mkdir -p $(dirname $COL); cp -r $PROJ/resume_synthlearn/collision $COL; }
python -m synth.batch --assets $PROJ/data/synth/assets_nv.jsonl --root $OUT \
  --n $N --start $START --seed $SEED --spp 64 --views 24 --preset hard --physics mpm --mpm-time 1.0 \
  --split $SPLIT --splits-json $PROJ/data/synth/splits_nv.json --collision-cache $COL \
  --noise-profile ${NOISE:-iphone_v2} --v5-foods \
  --blender $PROJ/blender/blender-4.2.1-linux-x64 ${EXTRA:-}
