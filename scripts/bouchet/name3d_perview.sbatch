#!/bin/bash
#SBATCH --job-name=name3d_perview
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/name3d/logs/%x-%j.out
# name3d arm G: per-view open names recovered from the cached calls of a grid run + bge-large cosines to the V1 labels.  CPU.  env: CODE RUN MODEL OUT [SPLIT B0 N3D SRCS]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
: "${CODE:?}"; : "${RUN:?}"; : "${MODEL:?}"; : "${OUT:?}"
B0=${B0:-$S/name3d/b0}; N3D=${N3D:-$S/name3d/bundle_dev}
source $P/envs/vlm/bin/activate
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH=$CODE/pipeline OMP_NUM_THREADS=8
cd $CODE/pipeline
python -u -m eval.name3d_perview --b0 $B0 --n3d $N3D --run $RUN --model $MODEL --out $OUT --split ${SPLIT:-dev} --srcs ${SRCS:-gt,sam} 2>&1 | grep -v "Loading weights\|it/s"
rc=$?; echo "$(date -Is) name3d_perview $MODEL rc=$rc" | tee -a $S/name3d/STATUS.md
