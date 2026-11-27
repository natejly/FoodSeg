#!/bin/bash
#SBATCH --job-name=mf3d_B
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100,gpu_h200
#SBATCH --exclude=a1127u05n01
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=64G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
#
# Run B (full pipeline: VLM names -> SAM 3 masks -> lift -> volume/mass) on the MF3D fake scans, one shard per task.
#   NSHARDS=10 sbatch --array=0-9 --export=ALL,NSHARDS=10 scripts/bouchet/mf3d_e2e_B.sbatch [mf3d_e2e_run args]
# Stage 1: vLLM (Qwen3-VL-8B, offline) names this shard's scans; stage 2: vLLM stopped, SAM 3 run_meal on each
# (same two-stage split as demo.sbatch; equals run_meal --segment --vlm-names).
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
SCANS=${SCANS:-$PROJ/data/metafood3d/e2e_scans}; RES=${RES:-$PROJ/results/metafood3d/e2e/raw}
SH=${SLURM_ARRAY_TASK_ID:-0}; NS=${NSHARDS:-1}
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
[ "${used:-0}" -le 2048 ] || { echo "pre-flight: GPU already has ${used} MiB in use (not ours); exiting"; exit 3; }
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 OPENAI_BASE_URL=http://localhost:8000/v1 OPENAI_API_KEY=EMPTY
PORT=$((8000 + SH % 50)); export OPENAI_BASE_URL=http://localhost:$PORT/v1
( source $PROJ/envs/vlm/bin/activate
  export LD_LIBRARY_PATH=$PROJ/envs/thesis/lib:${LD_LIBRARY_PATH:-}
  exec vllm serve Qwen/Qwen3-VL-8B-Instruct --port $PORT --max-model-len 16384 --gpu-memory-utilization 0.85 \
    --limit-mm-per-prompt '{"image":5}' --max-num-seqs 64 ) > $PROJ/logs/vllm-$SLURM_JOB_ID.log 2>&1 &
VPID=$!
trap 'pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true' EXIT
up=0
for i in $(seq 1 240); do
  curl -sf http://localhost:$PORT/health >/dev/null && { up=1; break; }
  kill -0 $VPID 2>/dev/null || break
  sleep 5
done
[ $up = 1 ] || { echo "FATAL: vLLM failed to start (logs/vllm-$SLURM_JOB_ID.log)"; tail -30 $PROJ/logs/vllm-$SLURM_JOB_ID.log; exit 1; }
( source $PROJ/envs/vlm/bin/activate; export LD_LIBRARY_PATH=$PROJ/envs/thesis/lib:${LD_LIBRARY_PATH:-}
  cd $PROJ/pipeline; PYTHONPATH=$PROJ/pipeline python -u -m eval.mf3d_e2e_run $SCANS $RES names --shard $SH --nshards $NS "$@" ) || echo "WARNING: naming stage failed"
pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true; wait $VPID 2>/dev/null || true
for i in $(seq 1 24); do
  [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)" -le 2048 ] && break; sleep 5
done
module load miniconda CUDA/12.8.0
source activate $PROJ/envs/thesis
cd $PROJ/pipeline
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/pipeline
python -u -m eval.mf3d_e2e_run $SCANS $RES B --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --shard $SH --nshards $NS "$@"
