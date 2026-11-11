#!/bin/bash
#SBATCH --job-name=mf3d_intB
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu,gpu_h100,gpu_h200,gpu_b200
#SBATCH --constraint=gpu:l40s|gpu:a40|gpu:h100|gpu:h200
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=64G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Integrated benchmark, run B (full pipeline), plane volume: stage 1 vLLM names (this shard), stage 2 SAM 3 + lift + volume + mass on symlink views
# (own masks/, source scans untouched). Code = $PROJ/pipeline_integrated (scripts/bouchet/mf3d_integrated_sync.sh). The auto volume run
# (mf3d_integrated_cpu.sbatch CFG=Bauto, CPU) reuses these masks.
#   NSHARDS=12 sbatch --array=0-11 --export=ALL,NSHARDS=12 scripts/bouchet/mf3d_integrated_B.sbatch [mf3d_e2e_run args]
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$PROJ/pipeline_integrated/pipeline
SCANS=$PROJ/data/metafood3d/e2e_scans; VIEWS=$PROJ/data/metafood3d/e2e_scans_integrated
RES=${RES:-$PROJ/results/metafood3d/e2e/runs/integrated_v1/plane/raw}
SH=${SLURM_ARRAY_TASK_ID:-0}; NS=${NSHARDS:-1}
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
[ "${used:-0}" -le 2048 ] || { echo "pre-flight: GPU already has ${used} MiB in use (not ours); exiting"; exit 3; }
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 OPENAI_API_KEY=EMPTY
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
  cd $CODE; PYTHONPATH=$CODE python -u -m eval.mf3d_e2e_run $SCANS $RES names --shard $SH --nshards $NS "$@" ) || echo "WARNING: naming stage failed"
pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true; wait $VPID 2>/dev/null || true
for i in $(seq 1 24); do
  [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)" -le 2048 ] && break; sleep 5
done
module load miniconda CUDA/12.8.0
source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE
python -u -m eval.mf3d_e2e_run $SCANS $RES B --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --view-root $VIEWS/Bplane --shard $SH --nshards $NS "$@"
