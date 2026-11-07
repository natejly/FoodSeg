#!/bin/bash
#SBATCH --job-name=naming_mvq
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100,gpu_h200
#SBATCH --gpus=1
#SBATCH --exclude=a1127u05n01   # GPU0 there has a stray 74 GB process (pid 571610, not ours)
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=3:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
#
# Multi-view naming (overhead + K=4 side frames, atomic prompt, n5k) with Qwen via vLLM. Hopper only (see naming_bench.sbatch).
#   sbatch scripts/bouchet/naming_mv_qwen.sbatch Qwen/Qwen3-VL-8B-Instruct
# Smoke: sbatch --partition=gpu_devel --time=0:40:00 --export=ALL,N=3,OUT=$HOME/scratch_cpsc4900/cpsc4900_njl36/mv_smoke scripts/bouchet/naming_mv_qwen.sbatch <model>
set -euo pipefail
MODEL=${1:?model id}
N=${N:-0}
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
OUT=${OUT:-$PROJ/results/naming/multiview}
K=${K:-4}
source $PROJ/envs/vlm/bin/activate
export HF_HOME=$PROJ/checkpoints/hf_cache HF_TOKEN_PATH=~/.cache/huggingface/token
export VLLM_USE_FLASHINFER_SAMPLER=0   # flashinfer sampler JIT needs nvcc, which compute nodes lack
export VLLM_USE_DEEP_GEMM=0   # DeepGEMM JIT needs a CUDA toolkit; compute nodes have none
export LD_LIBRARY_PATH=$PROJ/envs/thesis/lib:${LD_LIBRARY_PATH:-}   # venv python is the conda one; needs its libstdc++ (sqlite3)
export PYTHONPATH=$PROJ/pipeline OPENAI_BASE_URL=http://localhost:8000/v1 OPENAI_API_KEY=EMPTY PROJ
cd $PROJ/pipeline
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
# a1127* H100 nodes: two jobs both landed on cuda:0 although Slurm gave them different GPU indices (CVD unset), so bind explicitly
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
echo "SLURM_JOB_GPUS=${SLURM_JOB_GPUS:-unset} SLURM_STEP_GPUS=${SLURM_STEP_GPUS:-unset}"
echo "CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-unset}"   # Slurm-assigned GPU; never overridden here
used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
[ "${used:-0}" -le 2048 ] || { echo "pre-flight: GPU already has ${used} MiB in use (not ours); exiting"; exit 3; }
python -c "import vllm,torch,transformers;print('vllm',vllm.__version__,'torch',torch.__version__,'cuda',torch.version.cuda,'transformers',transformers.__version__)"

vllm serve "$MODEL" --port 8000 --max-model-len 16384 --gpu-memory-utilization 0.85 \
  --limit-mm-per-prompt '{"image":5}' --max-num-seqs 64 > $PROJ/logs/vllm-$SLURM_JOB_ID.log 2>&1 &
VPID=$!
trap 'exit 143' TERM INT   # scancel/SIGTERM -> run the EXIT trap below
trap 'pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true' EXIT   # also reap the EngineCore child
for i in $(seq 1 360); do   # up to 30 min (first run downloads weights)
  curl -sf http://localhost:8000/health >/dev/null && break
  kill -0 $VPID 2>/dev/null || { echo "vllm died"; tail -30 $PROJ/logs/vllm-$SLURM_JOB_ID.log; exit 1; }
  sleep 5
done
curl -sf http://localhost:8000/health >/dev/null || { echo "vllm health timeout"; exit 1; }

rc=0
python -m eval.naming_bench gen --dataset n5k --prompt atomic --model "$MODEL" --views $K --n $N --out "$OUT" --workers 32 || rc=$?
kill $VPID; wait $VPID 2>/dev/null || true
if [ $rc -eq 0 ]; then
  python -m eval.naming_bench score --dataset n5k --prompt atomic --model "$MODEL" --out "$OUT" || rc=$?
  python -m eval.naming_bench score --dataset n5k --prompt atomic --model "$MODEL" --out $PROJ/results/naming \
    --restrict "$OUT/$(basename $MODEL)/atomic/n5k/preds.jsonl" || echo "restricted single-view score failed"
fi
[ $rc -eq 0 ] && exit 0   # vLLM teardown makes the shell exit non-zero otherwise
exit $rc
