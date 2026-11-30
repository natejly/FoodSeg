#!/bin/bash
#SBATCH --job-name=nm_ctl
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_devel
#SBATCH --constraint=gpu:h200
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=64G
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# Control (NAMING_PREREG Amendment 1): stock crop_vote twice + signals-on, same node/server, pilot keys. Needs CODEDIR, KEYS.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$CODEDIR/pipeline
MODEL=Qwen/Qwen3-VL-8B-Instruct; X=$PROJ/results/metafood3d/e2e/runs/naming_v2/exp
for t in ctlA ctlB ctlC; do mkdir -p $X/$t; ln -sfn ../boxes $X/$t/boxes; done
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 OPENAI_API_KEY=EMPTY
PORT=$((8100 + SLURM_JOB_ID % 50)); export OPENAI_BASE_URL=http://localhost:$PORT/v1
source $PROJ/envs/vlm/bin/activate
export LD_LIBRARY_PATH=$PROJ/envs/thesis/lib:${LD_LIBRARY_PATH:-}
vllm serve $MODEL --port $PORT --max-model-len 16384 --gpu-memory-utilization 0.88 \
  --limit-mm-per-prompt '{"image":5}' --max-num-seqs 64 > $PROJ/logs/vllm-$SLURM_JOB_ID.log 2>&1 &
VPID=$!
trap 'pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true' EXIT
up=0
for i in $(seq 1 360); do curl -sf http://localhost:$PORT/health >/dev/null && { up=1; break; }; kill -0 $VPID 2>/dev/null || break; sleep 5; done
[ $up = 1 ] || { echo "FATAL: vLLM failed"; exit 1; }
cd $CODE; export NAMING_MODEL=$MODEL PYTHONPATH=$CODE
S=$PROJ/data/metafood3d/e2e_scans
for t in ctlA ctlB; do python -u -m eval.mf3d_naming_exp names $S $X/$t --configs crop_vote --variants orbit --workers 48 --keys-file $KEYS; done
python -u -m eval.mf3d_naming_exp signals $S $X/ctlC --variants orbit --workers 48 --keys-file $KEYS
echo done
