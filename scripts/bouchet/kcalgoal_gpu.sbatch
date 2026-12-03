#!/bin/bash
#SBATCH --job-name=kcalgoal_gpu
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100,gpu_h200,gpu_rtx6000
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=64G
#SBATCH --time=12:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/kcalgoal/logs/%x-%j.out
#
# End-to-end calorie baseline, GPU part: vLLM (Qwen3-VL-8B, 45 % of the GPU) + SAM 3 share one GPU; eval.kcal_e2e_run does the 3 arms per scene.
# Resumable and work-stealing (finished scenes/arms are skipped, .claim dirs), so 2 copies of this job can run at once (max 2 GPU jobs).
#   export CODE=$P/kcalgoal/code_<sha8>; sbatch --export=ALL $CODE/scripts/bouchet/kcalgoal_gpu.sbatch
# env: CODE (required), LIST (default $P/kcalgoal/list.txt), ROOT (default $S/kcalgoal/e2e), ARMS (default vlm,gtnames,gtmasks), SEED (default 0: scene order shuffle per copy)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
: "${CODE:?export CODE=$P/kcalgoal/code_<sha8>}"
LIST=${LIST:-$P/kcalgoal/list.txt}; ROOT=${ROOT:-$S/kcalgoal/e2e}; ARMS=${ARMS:-vlm,gtnames,gtmasks}
mkdir -p "$ROOT" $P/kcalgoal/logs
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
[ -d "$HF_HOME/hub/models--facebook--sam3" ] || { echo "FATAL: SAM 3 weights missing"; exit 1; }
[ -d "$HF_HOME/hub/models--Qwen--Qwen3-VL-8B-Instruct" ] || { echo "FATAL: Qwen3-VL-8B weights missing"; exit 1; }
[ -d "$CODE/data/fndds" ] && [ -f "$CODE/data/nutrition_local.csv" ] && [ -f "$CODE/results/plated_volume/frozen/stack_sam_v2.pkl" ] || { echo "FATAL: deploy lacks data/fndds, nutrition_local.csv or the checkpoint"; exit 1; }
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
PORT=$((8000 + SLURM_JOB_ID % 500))
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 OPENAI_BASE_URL=http://localhost:$PORT/v1 OPENAI_API_KEY=EMPTY NAMING_MODEL=Qwen/Qwen3-VL-8B-Instruct
export KCAL_FALLBACK_CACHE=$ROOT/kcal_cache_$SLURM_JOB_ID.json
( source $P/envs/vlm/bin/activate
  export LD_LIBRARY_PATH=$P/envs/thesis/lib:${LD_LIBRARY_PATH:-}
  exec vllm serve Qwen/Qwen3-VL-8B-Instruct --port $PORT --max-model-len 16384 --gpu-memory-utilization 0.45 \
    --limit-mm-per-prompt '{"image":5}' --max-num-seqs 64 ) > $P/kcalgoal/logs/vllm-$SLURM_JOB_ID.log 2>&1 &
VPID=$!
trap 'pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true' EXIT
up=0
for i in $(seq 1 240); do curl -sf http://localhost:$PORT/health >/dev/null && { up=1; break; }; kill -0 $VPID 2>/dev/null || break; sleep 5; done
[ $up = 1 ] || { echo "FATAL: vLLM did not start (logs/vllm-$SLURM_JOB_ID.log)"; tail -20 $P/kcalgoal/logs/vllm-$SLURM_JOB_ID.log; exit 1; }
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
cd $CODE/pipeline
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE/pipeline
python -u -m eval.kcal_e2e_run --list "$LIST" --out "$ROOT" --arms "$ARMS" --seed ${SEED:-$SLURM_JOB_ID}
echo "KCALGOAL_GPU_DONE $(date -Is)" | tee -a $P/kcalgoal/STATUS.md
