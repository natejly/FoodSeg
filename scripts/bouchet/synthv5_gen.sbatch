#!/bin/bash
#SBATCH --job-name=v5gen
#SBATCH --account=cpsc4900
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthv5/logs/%x-%A_%a.out
# v5 plated scenes: iphone_v2 LiDAR noise (NOISE=iphone_v1 for the smoke) + procedural foods that never appeared in training (synth.foods_v5), food meshes only from the
# TEST or NOVEL pool (assets never in the 820 training scenes). Work stealing by block like runmeal_learned_gen.sbatch.
#   SMOKE (5 scenes):  sbatch --partition=gpu_rtx6000 --gpus=1 --array=0 --export=ALL,SPLIT=test,START=5000,N=5,OUT=<root> scripts/bouchet/synthv5_gen.sbatch
#   env: NOISE (default iphone_v2)  SPLIT=test|novel  START=<first scene index>  N=<scenes per task>  SEED (default 5)  OUT (default scratch/synthv5/<SPLIT>)
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=$PROJ/resume_synthv5/code
SPLIT=${SPLIT:?}; N=${N:-10}; SEED=${SEED:-5}; B=${SLURM_ARRAY_TASK_ID:-0}
START=$(( ${START:?} + B * N ))
OUT=${OUT:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthv5/$SPLIT}
mkdir -p "$PROJ/resume_synthv5/logs" "$OUT"
export TMPDIR=/tmp/v5gen_${SLURM_JOB_ID}
mkdir -p "$TMPDIR"; trap 'rm -rf "$TMPDIR"' EXIT; trap 'exit 143' TERM
module load miniconda CUDA/12.8.0
source activate $PROJ/envs/synth
cd $CODE/pipeline
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true
echo "split $SPLIT start $START n $N seed $SEED out $OUT host $(hostname)"
COL=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthv5/collision
[ -d $COL ] || { mkdir -p $(dirname $COL); cp -r $PROJ/resume_synthlearn/collision $COL; }
python -m synth.batch --assets $PROJ/data/synth/assets_nv.jsonl --root $OUT \
  --n $N --start $START --seed $SEED --spp 64 --views 24 --preset hard --physics mpm --mpm-time 1.0 \
  --split $SPLIT --splits-json $PROJ/data/synth/splits_nv.json --collision-cache $COL \
  --noise-profile ${NOISE:-iphone_v2} --v5-foods \
  --blender $PROJ/blender/blender-4.2.1-linux-x64 ${EXTRA:-}
