#!/bin/bash
#SBATCH --job-name=name3d_vlm
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000,gpu_h100
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=06:00:00
#SBATCH --nice=300
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/name3d/logs/%x-%j.out
#
# name3d VLM arms (docs/NAME_3D.md): for each model start vLLM, run eval.name3d_run, stop vLLM.  ONE job, models in sequence; a model that fails to start is logged and skipped.
#   export CODE=...   export OUT=$S/name3d/out/<tag>   export SPLIT=dev
#   export MODELS="q8|Qwen/Qwen3-VL-8B-Instruct|0.50||ARGS  q4|$S/name3d/models/qwen3vl_4b|0.50||ARGS ..."   (tag|model path or HF id|gpu mem util|extra_body json|run args; spaces inside run args as '~')
#   optional: B0 (default $S/name3d/b0)  N3D (default $S/name3d/bundle_dev)  HFHOME
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
: "${CODE:?}"; : "${MODELS:?}"; : "${OUT:?}"; : "${SPLIT:?}"
B0=${B0:-$S/name3d/b0}; N3D=${N3D:-$S/name3d/bundle_dev}; HFHOME=${HFHOME:-$P/checkpoints/hf_cache}
mkdir -p $OUT $S/name3d/logs
export HF_HOME=$HFHOME HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
source $P/envs/vlm/bin/activate
export LD_LIBRARY_PATH=$P/envs/thesis/lib:${LD_LIBRARY_PATH:-}
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 OPENAI_API_KEY=EMPTY PYTHONPATH=$CODE/pipeline
for spec in $MODELS; do
  IFS='|' read -r TAG MPATH GMU EXTRA ARGS <<< "$spec"
  ARGS=${ARGS//\~/ }
  PORT=$((8000 + (SLURM_JOB_ID + RANDOM) % 500)); export OPENAI_BASE_URL=http://localhost:$PORT/v1
  echo "$(date -Is) start $TAG $MPATH"
  vllm serve "$MPATH" --served-model-name "$TAG" --port $PORT --max-model-len 20000 --gpu-memory-utilization $GMU \
    --limit-mm-per-prompt '{"image":6}' --max-num-seqs 64 > $S/name3d/logs/vllm-$SLURM_JOB_ID-$TAG.log 2>&1 &
  VPID=$!
  up=0
  for i in $(seq 1 480); do curl -sf http://localhost:$PORT/health >/dev/null && { up=1; break; }; kill -0 $VPID 2>/dev/null || break; sleep 5; done
  if [ $up = 1 ]; then
    (nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -l 5 > $S/name3d/logs/gpumem-$SLURM_JOB_ID-$TAG.csv 2>/dev/null) & MPID=$!
    EB=""; [ -n "$EXTRA" ] && EB="--extra-body $EXTRA"
    (cd $CODE/pipeline && python -u -m eval.name3d_run --b0 $B0 --n3d $N3D --out $OUT/$TAG --model $TAG --split $SPLIT $EB $ARGS)
    rc=$?; echo "$(date -Is) name3d $TAG $SPLIT rc=$rc" | tee -a $S/name3d/STATUS.md
    kill $MPID 2>/dev/null
    grep -E "Model loading took|Available KV cache memory|GPU KV cache size" $S/name3d/logs/vllm-$SLURM_JOB_ID-$TAG.log | head -5 > $OUT/$TAG/$SPLIT/vllm_mem.txt
    sort -n $S/name3d/logs/gpumem-$SLURM_JOB_ID-$TAG.csv | tail -1 > $OUT/$TAG/$SPLIT/gpumem_peak_mib.txt
  else
    echo "$(date -Is) $TAG: vLLM did not start (logs/vllm-$SLURM_JOB_ID-$TAG.log)" | tee -a $S/name3d/STATUS.md; tail -25 $S/name3d/logs/vllm-$SLURM_JOB_ID-$TAG.log
  fi
  pkill -P $VPID 2>/dev/null; kill $VPID 2>/dev/null; wait $VPID 2>/dev/null; sleep 10
done
echo "NAME3D_VLM_DONE $(date -Is)" | tee -a $S/name3d/STATUS.md
