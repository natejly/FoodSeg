#!/bin/bash
#SBATCH --job-name=name3d_embed
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000,gpu_h100
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=01:00:00
#SBATCH --nice=300
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/name3d/logs/%x-%j.out
# name3d arm C: SigLIP 2 / open_clip image-text retrieval over instance views (docs/NAME_3D.md).  env: CODE, SPLIT (dev), EMB (list of name=path, transformers), OCLIP (optional name=path list), OUT
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
: "${CODE:?}"; : "${SPLIT:?}"; : "${OUT:?}"
B0=${B0:-$S/name3d/b0}; N3D=${N3D:-$S/name3d/bundle_dev}
mkdir -p $OUT
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
source $P/envs/vlm/bin/activate
export LD_LIBRARY_PATH=$P/envs/thesis/lib:${LD_LIBRARY_PATH:-} PYTHONPATH=$CODE/pipeline${OCSITE:+:$OCSITE}
FL=""; for e in ${EMB:-}; do FL="$FL --emb $e"; done; for e in ${OCLIP:-}; do FL="$FL --openclip $e"; done
(cd $CODE/pipeline && python -u -m eval.name3d_embed --b0 $B0 --n3d $N3D --out $OUT --split $SPLIT $FL)
echo "$(date -Is) name3d_embed $SPLIT rc=$?" | tee -a $S/name3d/STATUS.md
