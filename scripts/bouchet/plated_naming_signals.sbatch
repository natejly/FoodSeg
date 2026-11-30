#!/bin/bash
#SBATCH --job-name=pl_nm
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_devel
#SBATCH --constraint=gpu:h200
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=64G
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# Plated naming only (PLATED_NAMING_PREREG), signals ON. Needs the crops stage done. Submit:
#   sbatch --time=00:30:00 --export=ALL,CODEDIR=$PROJ/pipeline_namesig_3105f866 scripts/bouchet/plated_naming_signals.sbatch
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$CODEDIR/pipeline
MODEL=Qwen/Qwen3-VL-8B-Instruct
RES=$PROJ/results/user_hints/plated_naming; mkdir -p $RES
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
[ "${used:-0}" -le 2048 ] || { echo "pre-flight: GPU already has ${used} MiB in use; exiting"; exit 3; }
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 OPENAI_API_KEY=EMPTY
PORT=$((8100 + SLURM_JOB_ID % 50)); export OPENAI_BASE_URL=http://localhost:$PORT/v1
source $PROJ/envs/vlm/bin/activate
export LD_LIBRARY_PATH=$PROJ/envs/thesis/lib:${LD_LIBRARY_PATH:-}
vllm serve $MODEL --port $PORT --max-model-len 16384 --gpu-memory-utilization 0.88 \
  --limit-mm-per-prompt '{"image":5}' --max-num-seqs 64 > $PROJ/logs/vllm-$SLURM_JOB_ID.log 2>&1 &
VPID=$!
trap 'pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true' EXIT
up=0
for i in $(seq 1 360); do
  curl -sf http://localhost:$PORT/health >/dev/null && { up=1; break; }
  kill -0 $VPID 2>/dev/null || break
  sleep 5
done
[ $up = 1 ] || { echo "FATAL: vLLM failed"; tail -30 $PROJ/logs/vllm-$SLURM_JOB_ID.log; exit 1; }
echo "vllm up after $((i*5)) s"
cd $CODE; export NAMING_MODEL=$MODEL PYTHONPATH=$CODE
python -u -m eval.user_hints.plated_naming signals $RES --workers 48
echo done
