#!/bin/bash
#SBATCH --job-name=mf3dp_gen
#SBATCH --account=cpsc4900
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/mf3dplate/logs/%x-%A_%a.out
# MF3D plated pilot (scanned MetaFood3D meshes only) = the v7/v8 recipe (synthv8_gen.sbatch: hard preset, MPM, 24 views, 64 spp,
# iphone_v2 noise) with --mesh-only instead of --v5-foods and the MF3D asset index. No --split: the 56 objects are the whole pool.
#   env: CODE (code dir with COMMIT), START N SEED OUT.  submit: sbatch --partition=gpu_rtx6000 --gpus=1 --array=0-k --export=ALL,CODE=...,START=900000,N=1,SEED=900
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
SCR=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}
N=${N:-1}; SEED=${SEED:-901}; B=${SLURM_ARRAY_TASK_ID:-0}
START=$(( ${START:?} + B * N ))
OUT=${OUT:-$SCR/mf3dplate/pilot_v2}
mkdir -p "$OUT"
export TMPDIR=/tmp/mf3dpgen_${SLURM_JOB_ID}_${B}
mkdir -p "$TMPDIR"; trap "rm -rf $TMPDIR" EXIT; trap "exit 143" TERM
module load miniconda CUDA/12.8.0
source activate $PROJ/envs/synth
cd $CODE/pipeline
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true
echo "code $(cat $CODE/COMMIT) start $START n $N seed $SEED out $OUT host $(hostname)"
python -m synth.batch --assets $PROJ/mf3dplate/assets_mf3d.jsonl --root $OUT \
  --n $N --start $START --seed $SEED --spp ${SPP:-128} --views 24 --preset hard --physics mpm --mpm-time ${MPMT:-2.0} \
  --collision-cache $SCR/mf3dplate/collision --online-dir $PROJ/data/datasets/online \
  --noise-profile ${NOISE:-iphone_v2} --mesh-only --mesh-dish alternate --mesh-items ${ITEMS:-2 4} --mesh-scale 0.95 1.05 --asset-rejects $PROJ/mf3dplate/asset_rejects.json \
  --blender $PROJ/blender/blender-4.2.1-linux-x64 ${EXTRA:-}
