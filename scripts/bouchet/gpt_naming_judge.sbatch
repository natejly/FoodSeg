#!/bin/bash
#SBATCH --job-name=gpt_judge
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_devel
#SBATCH --constraint=gpu:h200
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=64G
#SBATCH --time=00:15:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# Text-only vLLM judge for results/gpt_naming/PREREG.md (existing plated_validate judge, unchanged prompt). Submit: sbatch --export=ALL,SPLIT=tune scripts/bouchet/gpt_naming_judge.sbatch ; inputs $PROJ/pv_gpt/pairs_$SPLIT.json + plated_validate.py
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
MODEL=Qwen/Qwen3-VL-8B-Instruct
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 OPENAI_API_KEY=EMPTY
PORT=$((8100 + SLURM_JOB_ID % 50)); export OPENAI_BASE_URL=http://localhost:$PORT/v1
source $PROJ/envs/vlm/bin/activate
export LD_LIBRARY_PATH=$PROJ/envs/thesis/lib:${LD_LIBRARY_PATH:-}
vllm serve $MODEL --port $PORT --max-model-len 4096 --gpu-memory-utilization 0.88 --max-num-seqs 64 > $PROJ/logs/vllm-$SLURM_JOB_ID.log 2>&1 &
VPID=$!
trap 'pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true' EXIT
up=0
for i in $(seq 1 150); do
  curl -sf http://localhost:$PORT/health >/dev/null && { up=1; break; }
  kill -0 $VPID 2>/dev/null || break
  sleep 5
done
[ $up = 1 ] || { echo "FATAL: vLLM failed"; tail -30 $PROJ/logs/vllm-$SLURM_JOB_ID.log; exit 1; }
echo "vllm up after $((i*5)) s"
python -u $PROJ/pv_gpt/plated_validate.py judge $PROJ/pv_gpt/pairs_$SPLIT.json $PROJ/pv_gpt/judged_$SPLIT.json
echo done
