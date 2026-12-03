#!/bin/bash
#SBATCH --job-name=realcheck_gpu
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000,gpu_h100
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=03:00:00
#SBATCH --nice=300
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/realcheck/logs/%x-%j.out
# realcheck GPU job (ONE at a time): stage 1 SAM 3 dump on the two real scans, stage 2 vLLM (Qwen3-VL-8B, 40 % of the GPU) + VLM naming arms.  env: CODE (deployed tree).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}
SC="$P/geom_real/scans/20261017_212836_scan $P/geom_real/scans/20261017_213105_scan"
OUT=$S/realcheck/gpu; mkdir -p $OUT
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export SAM3_WEIGHTS_SHA256=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e OMP_NUM_THREADS=2
export PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
cd $CODE/pipeline
python -u -m eval.realcheck_gpu sam --scans $SC --out $OUT/dump --n 48
echo "$(date -Is) realcheck sam rc=$?" >> $P/realcheck/STATUS.md
PORT=$((8000 + SLURM_JOB_ID % 500))
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 OPENAI_BASE_URL=http://localhost:$PORT/v1 OPENAI_API_KEY=EMPTY NAMING_MODEL=Qwen/Qwen3-VL-8B-Instruct
( source $P/envs/vlm/bin/activate
  export LD_LIBRARY_PATH=$P/envs/thesis/lib:${LD_LIBRARY_PATH:-}
  exec vllm serve Qwen/Qwen3-VL-8B-Instruct --port $PORT --max-model-len 16384 --gpu-memory-utilization 0.45 \
    --limit-mm-per-prompt '{"image":5}' --max-num-seqs 64 ) > $S/realcheck/logs/vllm-$SLURM_JOB_ID.log 2>&1 &
VPID=$!
trap 'pkill -P $VPID 2>/dev/null || true; kill $VPID 2>/dev/null || true' EXIT
up=0
for i in $(seq 1 240); do curl -sf http://localhost:$PORT/health >/dev/null && { up=1; break; }; kill -0 $VPID 2>/dev/null || break; sleep 5; done
[ $up = 1 ] || { echo "FATAL: vLLM did not start"; tail -20 $S/realcheck/logs/vllm-$SLURM_JOB_ID.log; exit 1; }
python -u -m eval.realcheck_gpu name --scans $SC --masks-from $P/geom_real/masks --out $OUT --reps 6
echo "$(date -Is) realcheck name rc=$?  REALCHECK_GPU_DONE" >> $P/realcheck/STATUS.md
