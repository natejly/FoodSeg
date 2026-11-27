#!/bin/bash
#SBATCH --job-name=sl_train
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h200
#SBATCH --gres=gpu:h200:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=12:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/sam3_lora/logs/%x-%j.out
# SAM 3 LoRA training (eval.sam3_lora.train). RUN=<name> [ARGS="k=v k=v"] [RESUME=1].  Code: $W/traincode (rsync of pipeline/ + scripts/, never sync.sh); eval tree $W/code is NOT touched.
#   sbatch --export=ALL,RUN=pilot,ARGS="scenes=150 epochs=2" scripts/bouchet/sam3_lora_train.sbatch
#   prep (CPU, once):  sbatch -p day --gpus=0 --mem=32G --time=04:00:00 --export=ALL,PREP=1 scripts/bouchet/sam3_lora_train.sbatch
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; W=$PROJ/sam3_lora; CODE=$W/traincode
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
module load miniconda CUDA/12.8.0; source activate $PROJ/envs/thesis    # read-only use of the shared env
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
PY=$W/env/bin/python
mkdir -p $W/logs $W/runs
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader 2>/dev/null || true
cd $CODE/pipeline; export PYTHONPATH=$CODE:$CODE/pipeline
if [ -n "${PREP:-}" ]; then
  $PY -u -m eval.sam3_lora.train prep --splits $W/splits --out $W/data/train_all; exit 0
fi
mkdir -p $W/cwd/sam3; ln -sfn $W/tools/community/sam3/assets $W/cwd/sam3/assets   # trainer opens sam3/assets/bpe... relative to cwd
cd $W/cwd
$PY -u -m eval.sam3_lora.train train --run ${RUN:?} --config $CODE/pipeline/eval/sam3_lora/train_config.yaml ${RESUME:+--resume} ${ARGS:-}
