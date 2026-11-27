#!/bin/bash
#SBATCH --job-name=sl_chk
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_devel
#SBATCH --gres=gpu:h200:1
#SBATCH --cpus-per-task=6
#SBATCH --mem=64G
#SBATCH --time=00:40:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/sam3_lora/logs/%x-%j.out
# Fix round 1 checks on the adapter of the smoke run: SDPA patch vs original on real activations, extended merge-at-load check.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; W=$PROJ/sam3_lora; CODE=$W/code; COMM=$W/tools/community
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
module load miniconda CUDA/12.8.0; source activate $PROJ/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline
PY=$W/env/bin/python; OUT=${OUT:-$W/smoke}
nvidia-smi --query-gpu=name --format=csv,noheader
cd $W/cwd
$PY -u -m eval.sam3_lora.smoke sdpacheck --data $OUT/data --adapter $OUT/run/adapter.pt --community $COMM
$PY -u -m eval.sam3_lora.smoke eval --data $OUT/data --adapter $OUT/run/adapter.pt --community $COMM
