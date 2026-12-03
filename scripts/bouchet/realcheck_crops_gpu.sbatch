#!/bin/bash
#SBATCH --job-name=realcheck_gpu2
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000,gpu_h100
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=01:30:00
#SBATCH --nice=300
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/realcheck/logs/%x-%j.out
# realcheck GPU job 2 (ONE at a time): per-instance crop naming of the real scans with the frozen config of docs/CROP_NAMING.md (Qwen3-VL-8B, dim, 896 px, 4 views, O-dim-j/sc open then C-dim-a30 closed).  env: CODE.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}
SC="$P/geom_real/scans/20261017_212836_scan $P/geom_real/scans/20261017_213105_scan"
B=$S/realcheck/gpu/bundle; mkdir -p $B
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export PYTHONPATH=$CODE:$CODE/pipeline
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
cd $CODE/pipeline
python -u -m eval.realcheck_bundle --scans $SC --masks-from $P/geom_real/masks --out $B --vocab $S/cropname/bundle_hr/vocab.json || exit 1
echo "$(date -Is) realcheck bundle rc=$?" >> $P/realcheck/STATUS.md
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
PORT=$((8000 + SLURM_JOB_ID % 500)); export OPENAI_BASE_URL=http://localhost:$PORT/v1 OPENAI_API_KEY=EMPTY
source $P/envs/vlm/bin/activate
export LD_LIBRARY_PATH=$P/envs/thesis/lib:${LD_LIBRARY_PATH:-} VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0
vllm serve Qwen/Qwen3-VL-8B-Instruct --served-model-name qwen8b --port $PORT --max-model-len 20000 --gpu-memory-utilization 0.50 \
  --limit-mm-per-prompt '{"image":6}' --max-num-seqs 64 > $S/realcheck/logs/vllm2-$SLURM_JOB_ID.log 2>&1 &
VPID=$!
trap 'pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true' EXIT
up=0
for i in $(seq 1 360); do curl -sf http://localhost:$PORT/health >/dev/null && { up=1; break; }; kill -0 $VPID 2>/dev/null || break; sleep 5; done
[ $up = 1 ] || { echo "FATAL vLLM"; tail -20 $S/realcheck/logs/vllm2-$SLURM_JOB_ID.log; exit 1; }
for V in dim plain; do
python -u -m eval.cropname_run --bundle $B --out $S/realcheck/gpu/crops_$V --model qwen8b --split real --mask-srcs sam --variants $V --kinds O,C
echo "$(date -Is) realcheck cropname $V rc=$?" >> $P/realcheck/STATUS.md
done
echo "REALCHECK_GPU2_DONE $(date -Is)" >> $P/realcheck/STATUS.md
