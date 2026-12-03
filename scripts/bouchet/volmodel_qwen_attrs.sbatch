#!/bin/bash
#SBATCH --job-name=volmodel_qwen
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_devel,gpu_h100,gpu_h200
#SBATCH --constraint=gpu:h100|gpu:h200
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=64G
#SBATCH --time=01:30:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/volmodel/logs/%x-%j.out
# M5(a): Qwen3-VL-8B structured shape attributes per oracle name (names.json) and per item with its best-view crop (items.json).  NOT SUBMITTED (GPU queue saturated; see
# docs/VOLUME_MODEL.md).  Request: 1 GPU (H100 or H200, 80 GB; the 8B model in bf16 needs about 20 GB plus KV cache), 6 CPUs, 64 GB RAM, about 20-40 min wall (model load ~3 min, then
# ~180 name requests + ~2,700 item requests of ~100 output tokens at batch 64).  Export CODE (deployed tree) and REQ (dir holding names.json, items.json); writes $REQ/attrs_names.jsonl, attrs_items.jsonl.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
MODEL=Qwen/Qwen3-VL-8B-Instruct
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
[ "${used:-0}" -le 2048 ] || { echo "pre-flight: GPU already has ${used} MiB in use; exiting"; exit 3; }
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 OPENAI_API_KEY=EMPTY
PORT=$((8100 + SLURM_JOB_ID % 50)); export OPENAI_BASE_URL=http://localhost:$PORT/v1
source $PROJ/envs/vlm/bin/activate
export LD_LIBRARY_PATH=$PROJ/envs/thesis/lib:${LD_LIBRARY_PATH:-}
vllm serve $MODEL --port $PORT --max-model-len 8192 --gpu-memory-utilization 0.88 --limit-mm-per-prompt '{"image":1}' --max-num-seqs 64 > $PROJ/logs/vllm-$SLURM_JOB_ID.log 2>&1 &
VPID=$!
trap 'pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true' EXIT
up=0
for i in $(seq 1 360); do curl -sf http://localhost:$PORT/health >/dev/null && { up=1; break; }; kill -0 $VPID 2>/dev/null || break; sleep 5; done
[ $up = 1 ] || { echo "FATAL: vLLM failed"; tail -30 $PROJ/logs/vllm-$SLURM_JOB_ID.log; exit 1; }
cd $CODE/pipeline; export PYTHONPATH=$CODE/pipeline
python -u -m eval.volmodel_qwen attrs --requests $REQ/names.json --out $REQ/attrs_names.jsonl
python -u -m eval.volmodel_qwen attrs --requests $REQ/items.json --out $REQ/attrs_items.jsonl --crop
echo done
