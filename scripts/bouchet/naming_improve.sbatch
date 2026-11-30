#!/bin/bash
#SBATCH --job-name=nm_imp
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_devel
#SBATCH --constraint=gpu:h200
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=64G
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# NAMING_IMPROVE_PREREG: plated naming variants + the existing judge, one vLLM server. Reuses the crops of job 35160181's pipeline. Submit:
#   sbatch --time=00:30:00 --export=ALL,CODEDIR=$PROJ/pipeline_naming_improve,HALF=tune,KEYS=$CODEDIR/../results/.../tune_keys.txt,VARIANTS=base+dish+sv+desc+top3+gcrop scripts/bouchet/naming_improve.sbatch
# Optional MF3D stage (TEST job only): add MF3D_KEYS=<file> MF3D_VARIANTS=base,<pick>
set -euo pipefail
# sbatch --export splits on commas, so pass variant lists joined with '+' (base+dish+...) and convert here
VARIANTS=${VARIANTS//+/,}; MF3D_VARIANTS=${MF3D_VARIANTS:-}; MF3D_VARIANTS=${MF3D_VARIANTS//+/,}
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$CODEDIR/pipeline
MODEL=Qwen/Qwen3-VL-8B-Instruct
CROPS=$PROJ/results/user_hints/plated_naming; OUT=$PROJ/results/user_hints/naming_improve/$HALF; mkdir -p $OUT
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
python -u -m eval.user_hints.naming_improve run $CROPS $OUT $KEYS $VARIANTS
if [ -n "${MF3D_KEYS:-}" ]; then
  python -u -m eval.user_hints.naming_improve mf3d $PROJ/data/metafood3d/e2e_scans $PROJ/results/metafood3d/e2e/runs/naming_v2/exp/boxes $PROJ/results/user_hints/naming_improve/mf3d_out $MF3D_KEYS $MF3D_VARIANTS
fi
python -u -m eval.user_hints.naming_improve judge $OUT
echo done
