#!/bin/bash
#SBATCH --job-name=name3d_pllm
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000,gpu_h100
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=03:00:00
#SBATCH --nice=300
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/name3d/logs/%x-%j.out
# name3d arm D3: PointLLM 7B v1.2 on the instance point clouds (docs/NAME_3D.md, A3).  env: CODE SPLIT OUT [ARGS]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
: "${CODE:?}"; : "${SPLIT:?}"; : "${OUT:?}"
B0=${B0:-$S/name3d/b0}; N3D=${N3D:-$S/name3d/bundle_dev}
mkdir -p $OUT
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
source $P/envs/vlm/bin/activate
export LD_LIBRARY_PATH=$P/envs/thesis/lib:${LD_LIBRARY_PATH:-} PYTHONPATH=$CODE/pipeline
cd $CODE/pipeline
python -u -m eval.name3d_pointllm --b0 $B0 --n3d $N3D --out $OUT --split $SPLIT --model $S/name3d/models/pointllm_7b_v12 ${ARGS:-}
rc=$?; echo "$(date -Is) name3d_pointllm $SPLIT rc=$rc" | tee -a $S/name3d/STATUS.md
