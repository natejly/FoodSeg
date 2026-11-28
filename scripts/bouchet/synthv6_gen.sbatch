#!/bin/bash
#SBATCH --job-name=v6gen
#SBATCH --account=cpsc4900
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/seg_upgrade/logs/%x-%A_%a.out
# v6 held-out set = the v5 recipe unchanged (synthv5_gen.sbatch, generator tree believed identical to v5 commit 56096043 synth/ plus its uncommitted working-tree edits; NOT yet verified, see results/seg_upgrade/V6.md), only SEED=6 and fresh scene indices.
#   Scene rng = default_rng([SEED, scene_index]); first 150: START=7000 N=10 --array=0-14; extension to 300 with the same recipe: START=7150 (same SEED) --array=0-14.
# v5 plated scenes: iphone_v2 LiDAR noise (NOISE=iphone_v1 for the smoke) + procedural foods that never appeared in training (synth.foods_v5), food meshes only from the
# TEST or NOVEL pool (assets never in the 820 training scenes). Work stealing by block like runmeal_learned_gen.sbatch.
#   SMOKE (5 scenes):  sbatch --partition=gpu_rtx6000 --gpus=1 --array=0 --export=ALL,SPLIT=test,START=5000,N=5,OUT=<root> scripts/bouchet/synthv6_gen.sbatch
#   env: NOISE (default iphone_v2)  SPLIT=test|novel  START=<first scene index>  N=<scenes per task>  SEED (default 6)  OUT (default scratch/synthv6/heldout)
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=$PROJ/seg_upgrade/v6_code
SPLIT=${SPLIT:?}; N=${N:-10}; SEED=${SEED:-6}; B=${SLURM_ARRAY_TASK_ID:-0}
START=$(( ${START:?} + B * N ))
OUT=${OUT:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthv6/heldout}
mkdir -p "$PROJ/seg_upgrade/logs" "$OUT"
export TMPDIR=/tmp/v6gen_${SLURM_JOB_ID}
mkdir -p "$TMPDIR"; trap 'rm -rf "$TMPDIR"' EXIT; trap 'exit 143' TERM
module load miniconda CUDA/12.8.0
source activate $PROJ/envs/synth
cd $CODE/pipeline
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true
echo "split $SPLIT start $START n $N seed $SEED out $OUT host $(hostname)"
COL=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthv6/collision
[ -d $COL ] || { mkdir -p $(dirname $COL); cp -r $PROJ/resume_synthlearn/collision $COL; }
python -m synth.batch --assets $PROJ/data/synth/assets_nv.jsonl --root $OUT \
  --n $N --start $START --seed $SEED --spp 64 --views 24 --preset hard --physics mpm --mpm-time 1.0 \
  --split $SPLIT --splits-json $PROJ/data/synth/splits_nv.json --collision-cache $COL \
  --noise-profile ${NOISE:-iphone_v2} --v5-foods \
  --blender $PROJ/blender/blender-4.2.1-linux-x64 ${EXTRA:-}
