#!/bin/bash
#SBATCH --job-name=n5k_e2e
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_devel
#SBATCH --constraint=gpu:h200
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=01:30:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# N5k end-to-end (results/n5k_e2e/PREREG.md), GPU stages: B0 names (vLLM Qwen3-VL-8B) then SAM 3 for arms B0 / B1 / ON.
#   sbatch --export=ALL,TAG=tune,IDS=tune_ids.txt,GPTNAMES=names_gpt_tune.json scripts/bouchet/n5k_e2e_gpu.sbatch
# Code dir $PROJ/n5k_e2e (fresh copy, COMMIT file, data/); never sync.sh.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; W=$PROJ/n5k_e2e; CODE=$W/pipeline; N5K=$PROJ/datasets/Nutrition5k
OUT=$W/runs/$TAG; mkdir -p $OUT
cat $W/COMMIT
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
[ "${used:-0}" -le 2048 ] || { echo "pre-flight: GPU already has ${used} MiB in use; exiting"; exit 3; }
export PYTHONPATH=$CODE
T0=$(date +%s)
if [ ! -s $OUT/names_qwen.json ]; then
  export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 OPENAI_API_KEY=EMPTY
  PORT=$((8100 + SLURM_JOB_ID % 50)); export OPENAI_BASE_URL=http://localhost:$PORT/v1
  source $PROJ/envs/vlm/bin/activate
  export LD_LIBRARY_PATH=$PROJ/envs/thesis/lib:${LD_LIBRARY_PATH:-}
  vllm serve Qwen/Qwen3-VL-8B-Instruct --port $PORT --max-model-len 16384 --gpu-memory-utilization 0.88 \
    --limit-mm-per-prompt '{"image":5}' --max-num-seqs 64 > $W/logs/vllm-$SLURM_JOB_ID.log 2>&1 &
  VPID=$!
  up=0
  for i in $(seq 1 360); do curl -sf http://localhost:$PORT/health >/dev/null && { up=1; break; }; kill -0 $VPID 2>/dev/null || break; sleep 5; done
  [ $up = 1 ] || { echo "FATAL: vLLM failed"; tail -30 $W/logs/vllm-$SLURM_JOB_ID.log; exit 1; }
  echo "vllm up after $((i*5)) s"
  export NAMING_MODEL=Qwen/Qwen3-VL-8B-Instruct
  (cd $CODE && python -u -m eval.n5k_e2e qwen $N5K $W/ids/$IDS $OUT/names_qwen.json --workers 32)
  pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true; sleep 15
  deactivate
fi
echo "qwen stage done at $(( $(date +%s) - T0 )) s"
module load miniconda CUDA/12.8.0; source activate $PROJ/envs/thesis
unset OPENAI_BASE_URL OPENAI_API_KEY
cd $CODE
python -m eval.n5k_e2e oracle $N5K $W/ids/$IDS $OUT/names_on.json
NAMES="B0=$OUT/names_qwen.json ON=$OUT/names_on.json"
[ -n "${GPTNAMES:-}" ] && NAMES="$NAMES B1=$W/$GPTNAMES"
python -u -m eval.n5k_e2e seg $N5K $W/ids/$IDS $OUT/seg $NAMES
echo "done at $(( $(date +%s) - T0 )) s"
