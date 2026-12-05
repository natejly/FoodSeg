#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000,gpu_h100
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=60G
#SBATCH --time=01:30:00
#SBATCH --nice=300
#SBATCH --job-name=nm2_kfb
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/namer2/logs/%x-%A.out
# MAIN/namer2: the pipeline's kcal fallback (shipped LLM ingredient breakdown, vLLM Qwen3-VL-8B) for the new names the nutrition table cannot price (docs/NAMER2.md 0.5): eval.namer2_fallback.
#   env: CODE (deployed tree)  NAMES (file, one name per line)  CACHE_IN  CACHE_OUT  [REPORT]  [MARK (dir for DONE / FAILED, default $S/namer2/kfb)]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; NAMES=${NAMES:?}; CACHE_IN=${CACHE_IN:?}; CACHE_OUT=${CACHE_OUT:?}; REPORT=${REPORT:-${CACHE_OUT%.json}.report.json}; MARK=${MARK:-$S/namer2/kfb}
mkdir -p $MARK $S/namer2/logs; rm -f $MARK/DONE $MARK/FAILED
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OPENAI_API_KEY=EMPTY NAMING_MODEL=Qwen/Qwen3-VL-8B-Instruct
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
PORT=$((8000 + (SLURM_JOB_ID + RANDOM) % 500)); export OPENAI_BASE_URL=http://localhost:$PORT/v1
LOG=$S/namer2/logs/vllm-$SLURM_JOB_ID-kfb.log
( source $P/envs/vlm/bin/activate; export LD_LIBRARY_PATH=$P/envs/thesis/lib:${LD_LIBRARY_PATH:-} VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0
  exec vllm serve Qwen/Qwen3-VL-8B-Instruct --served-model-name Qwen/Qwen3-VL-8B-Instruct --port $PORT --max-model-len 16384 --gpu-memory-utilization 0.45 --limit-mm-per-prompt '{"image":5}' --max-num-seqs 64 ) > $LOG 2>&1 &
VPID=$!
trap 'pkill -P $VPID 2>/dev/null; kill $VPID 2>/dev/null' EXIT
up=0; for i in $(seq 1 480); do curl -sf http://localhost:$PORT/health >/dev/null && { up=1; break; }; kill -0 $VPID 2>/dev/null || break; sleep 5; done
if [ $up != 1 ]; then echo "$(date -Is) nm2_kfb: vLLM did not start" | tee $MARK/FAILED; tail -25 $LOG; exit 1; fi
module load miniconda CUDA/12.8.0 >/dev/null 2>&1; source activate $P/envs/thesis
cd $CODE/pipeline; S0=$(date +%s)
python -u -m eval.namer2_fallback --names $NAMES --cache-in $CACHE_IN --cache-out $CACHE_OUT --report $REPORT
rc=$?
echo "$(date -Is) nm2_kfb ${SLURM_JOB_ID:-} rc=$rc wall $(( $(date +%s) - S0 ))s names=$(basename $NAMES) code=$(cat $CODE/COMMIT 2>/dev/null)" >> $S/namer2/STATUS.log
if [ $rc = 0 ]; then echo "$(date -Is) rc=0 $(cat $CODE/COMMIT 2>/dev/null)" > $MARK/DONE; else echo "$(date -Is) rc=$rc" > $MARK/FAILED; fi
exit $rc
