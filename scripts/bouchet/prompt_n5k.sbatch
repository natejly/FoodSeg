#!/bin/bash
#SBATCH --job-name=prompt_n5k
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu,gpu_h100,gpu_h200
#SBATCH --constraint=gpu:h100|gpu:h200
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=64G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# Prompt ablation (eval/prompt_n5k_ablate.py) on N5K plates + MF3D naming. Code copy: $PROJ/pipeline_naming (rsync, no --delete); never sync.sh.
#   sbatch --export=ALL,STEPS="n5k;mf3d",VARIANTS=old,new scripts/bouchet/prompt_n5k.sbatch
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$PROJ/pipeline_naming/pipeline
OUT=${OUT:-$PROJ/results/metafood3d/e2e/runs/prompt_n5k}; mkdir -p $OUT
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
[ "${used:-0}" -le 2048 ] || { echo "GPU busy"; exit 3; }
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 OPENAI_API_KEY=EMPTY
PORT=$((8100 + SLURM_JOB_ID % 50)); export OPENAI_BASE_URL=http://localhost:$PORT/v1
source $PROJ/envs/vlm/bin/activate
export LD_LIBRARY_PATH=$PROJ/envs/thesis/lib:${LD_LIBRARY_PATH:-}
vllm serve Qwen/Qwen3-VL-8B-Instruct --port $PORT --max-model-len 16384 --gpu-memory-utilization 0.88 \
  --limit-mm-per-prompt '{"image":5}' --max-num-seqs 64 > $PROJ/logs/vllm-$SLURM_JOB_ID.log 2>&1 &
VPID=$!
trap 'pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true' EXIT
up=0
for i in $(seq 1 360); do curl -sf http://localhost:$PORT/health >/dev/null && { up=1; break; }; kill -0 $VPID 2>/dev/null || break; sleep 5; done
[ $up = 1 ] || { echo "FATAL: vLLM failed"; tail -30 $PROJ/logs/vllm-$SLURM_JOB_ID.log; exit 1; }
cd $CODE; export NAMING_MODEL=Qwen/Qwen3-VL-8B-Instruct PYTHONPATH=$CODE
IFS=';' read -ra ST <<< "$STEPS"
for s in "${ST[@]}"; do python -u -m eval.prompt_n5k_ablate $s $OUT ${VARIANTS:+--variants ${VARIANTS//:/,}} ${XARGS:-}; done
