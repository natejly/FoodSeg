#!/bin/bash
#SBATCH --job-name=sl_smoke
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_devel
#SBATCH --gres=gpu:h200:1   # the community MHA is naive matmul attention (28 GiB alloc at batch 2 x ~15 prompts): needs >32 GB
#SBATCH --cpus-per-task=6
#SBATCH --mem=64G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/sam3_lora/logs/%x-%j.out
# SAM 3 LoRA tooling smoke test: ~20 frames -> COCO, 50 community-trainer steps, adapter through segment.Sam3ImageBackend.
# Code is rsynced to $PROJ/sam3_lora/code (never sync.sh); the community clone is $PROJ/sam3_lora/tools/community.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; W=$PROJ/sam3_lora; CODE=$W/code; COMM=$W/tools/community
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
module load miniconda CUDA/12.8.0; source activate $PROJ/envs/thesis    # read-only use of the shared env
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
PY=$W/env/bin/python   # venv (--system-site-packages of envs/thesis) + torchmetrics, decord; shared env untouched
OUT=${OUT:-$W/smoke}; mkdir -p $OUT $W/logs
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
cd $CODE/pipeline; export PYTHONPATH=$CODE:$CODE/pipeline
$PY -u -m eval.sam3_lora.smoke prep --out $OUT/data --splits $W/splits
mkdir -p $W/cwd/sam3; ln -sfn $COMM/sam3/assets $W/cwd/sam3/assets   # trainer opens sam3/assets/bpe... relative to cwd
cd $W/cwd; $PY -u -m eval.sam3_lora.smoke train --data $OUT/data --community $COMM --out $OUT/run --steps ${STEPS:-50}
cd $CODE/pipeline; $PY -u -m eval.sam3_lora.smoke eval --data $OUT/data --adapter $OUT/run/adapter.pt --community $COMM
