#!/bin/bash
#SBATCH --job-name=cropname_gpu
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000,gpu_h100
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=04:00:00
#SBATCH --nice=300
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/cropname/logs/%x-%j.out
#
# Crop-naming arms (docs/CROP_NAMING.md): for each model, start vLLM, run eval.cropname_run over a split, stop vLLM.  ONE job, models in sequence.
#   export MODELS="qwen8b|Qwen/Qwen3-VL-8B-Instruct|0.50|nothink foodr1|$P/cropname/models/Food-R1|0.50|think"   (tag|model path or HF id|gpu mem util|think/nothink[|runs])
#   export SPLIT=dev  (or test)   export KINDS=O,C,P   export SRCS=sam,gt   export VARIANTS=plain,dim,mark
#   export CODE=$P/cropname/code   export BUNDLE=$S/cropname/bundle   sbatch --export=ALL $CODE/../code/scripts/bouchet/cropname_gpu.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
: "${MODELS:?}"; : "${SPLIT:?}"
CODE=${CODE:-$P/cropname/code}; BUNDLE=${BUNDLE:-$S/cropname/bundle}; OUT=${OUT:-$S/cropname/out}
KINDS=${KINDS:-O,C,P}; SRCS=${SRCS:-sam,gt}; VARIANTS=${VARIANTS:-plain,dim,mark}
mkdir -p $P/cropname/logs $OUT
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
source $P/envs/vlm/bin/activate
export LD_LIBRARY_PATH=$P/envs/thesis/lib:${LD_LIBRARY_PATH:-}
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 OPENAI_API_KEY=EMPTY PYTHONPATH=$CODE
for spec in $MODELS; do
  IFS='|' read -r TAG MPATH GMU THINK RUNS <<< "$spec"
  PORT=$((8000 + (SLURM_JOB_ID + RANDOM) % 500)); export OPENAI_BASE_URL=http://localhost:$PORT/v1
  echo "$(date -Is) start $TAG $MPATH"
  vllm serve "$MPATH" --served-model-name "$TAG" --port $PORT --max-model-len 20000 --gpu-memory-utilization $GMU \
    --limit-mm-per-prompt '{"image":6}' --max-num-seqs 64 > $P/cropname/logs/vllm-$SLURM_JOB_ID-$TAG.log 2>&1 &
  VPID=$!
  up=0
  for i in $(seq 1 360); do curl -sf http://localhost:$PORT/health >/dev/null && { up=1; break; }; kill -0 $VPID 2>/dev/null || break; sleep 5; done
  if [ $up = 1 ]; then
    FLAGS=""; [ "$THINK" = think ] && FLAGS="--think"
    # RUNS (optional 5th field) = run1+run2+..., run = bundle_dir_name:variants:kinds:srcs:out_tag ; default = one run with $BUNDLE $VARIANTS $KINDS $SRCS into $OUT/$TAG
    [ -z "${RUNS:-}" ] && RUNS="$(basename $BUNDLE):$VARIANTS:$KINDS:$SRCS:$TAG"
    for run in ${RUNS//+/ }; do
      IFS=':' read -r RB RV RK RS RT <<< "$run"
      python -u -m eval.cropname_run --bundle $S/cropname/$RB --out $OUT/$RT --model $TAG --split $SPLIT --mask-srcs $RS --variants $RV --kinds $RK $FLAGS
      echo "$(date -Is) $TAG $RT rc=$?" | tee -a $P/cropname/STATUS.md
    done
  else
    echo "$(date -Is) $TAG: vLLM did not start (logs/vllm-$SLURM_JOB_ID-$TAG.log)" | tee -a $P/cropname/STATUS.md; tail -20 $P/cropname/logs/vllm-$SLURM_JOB_ID-$TAG.log
  fi
  pkill -P $VPID 2>/dev/null; kill $VPID 2>/dev/null; wait $VPID 2>/dev/null; sleep 10
done
echo "CROPNAME_GPU_DONE $(date -Is)" | tee -a $P/cropname/STATUS.md
