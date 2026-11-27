#!/bin/bash
#SBATCH --job-name=sl_bf16
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_devel
#SBATCH --gres=gpu:h200:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/sam3_lora/logs/%x-%j.out
# bf16 check (results/sam3_lora/TRAINING.md): same 40 optimizer steps (30 scenes, batch 1 x accum 4, seed 0) in fp32 and bf16 autocast; the bf16 run also exercises the validation path
# (val every 20 steps); then the SMOKE merged-adapter inference check (smoke eval: surgery vs load_adapter merge, production path) on the bf16 adapter.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; W=$PROJ/sam3_lora; CODE=$W/traincode; COMM=$W/tools/community
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
module load miniconda CUDA/12.8.0; source activate $PROJ/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline
PY=$W/env/bin/python
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
mkdir -p $W/cwd/sam3; ln -sfn $COMM/sam3/assets $W/cwd/sam3/assets
cd $W/cwd
COMMON="scenes=30 max_steps=40 batch_size=1 accum=4 epochs=1 seed=0 workers=4"
$PY -u -m eval.sam3_lora.train train --run chk_fp32 --config $CODE/pipeline/eval/sam3_lora/train_config.yaml $COMMON amp=none val_every=0
$PY -u -m eval.sam3_lora.train train --run chk_bf16 --config $CODE/pipeline/eval/sam3_lora/train_config.yaml $COMMON amp=bf16 val_every=20
$PY -u -m eval.sam3_lora.smoke eval --data $W/runs/chk_bf16/data --adapter $W/runs/chk_bf16/adapter_best.pt --community $COMM
