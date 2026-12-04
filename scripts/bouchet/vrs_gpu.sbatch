#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h200
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=80G
#SBATCH --time=04:00:00
#SBATCH --job-name=vrs_gpu
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/valrep/pipe/logs/%x-%A.out
# VAL REPEAT pipeline runs (track MAIN/valrep, development set, NOT sealed): the FROZEN-1 GPU stages (eval.frozen_gpu, UNCHANGED); a copy of scripts/bouchet/vfz_gpu.sbatch (MAIN/valdev) with the logs and the status line under
# $S/valrep/pipe, the capture default T2 and the partition gpu_h200 (the GPU type the existing T2 capture's GPU stages ran on: SAM 3 / vLLM numerics differ between GPU types, so a repeat is processed on the same type).  MODE:
#   a    shipped 8B namer (vLLM Qwen3-VL-8B) on the prep crops, then the SAM 3 dumps (generic + 8B names + oracle names for the diagnostic arms + aux)
#   b    A5: SigLIP 2 retrieval over the bundle crops, MiniCPM-V 4.6 closed-list choice (vLLM), then the SAM 3 dump of the A5 names (pass B)
#   kfb  kcal fallback (shipped LLM ingredient breakdown, vLLM Qwen3-VL-8B) for the items the nutrition table cannot price: eval.frozen_run price
#   mprice family M: eval.famm_run price on the M root (vLLM Qwen3-VL-8B only for names the copied cache does not hold)
#   env: CODE  ROOT  MODE  [CAPS (default T2)]  [ARMS (kfb, mprice)]  [CAPARG]  [NOORACLE=1: dump without the oracle-name prompts (real scans have no GT; NOT set for the repeats: the existing capture's dump had them)]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ROOT=${ROOT:?}; MODE=${MODE:?}; CAPS=${CAPS:-T2}; V=$S/valrep/pipe; LOG=$V/logs
case "$ROOT" in $S/valrep/*) ;; *) echo "FATAL: ROOT must be under $S/valrep"; exit 2;; esac
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OPENAI_API_KEY=EMPTY KCAL_FALLBACK_CACHE=$ROOT/kcal_cache.json
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
VPID=""
serve() {   # model, served name, gpu mem util, max len, images
  PORT=$((8000 + (SLURM_JOB_ID + RANDOM) % 500)); export OPENAI_BASE_URL=http://localhost:$PORT/v1
  ( source $P/envs/vlm/bin/activate; export LD_LIBRARY_PATH=$P/envs/thesis/lib:${LD_LIBRARY_PATH:-} VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0
    exec vllm serve "$1" --served-model-name "$2" --port $PORT --max-model-len $4 --gpu-memory-utilization $3 --limit-mm-per-prompt "{\"image\":$5}" --max-num-seqs 64 ) > $LOG/vllm-$SLURM_JOB_ID-$MODE-${2//\//_}.log 2>&1 &
  VPID=$!
  up=0; for i in $(seq 1 480); do curl -sf http://localhost:$PORT/health >/dev/null && { up=1; break; }; kill -0 $VPID 2>/dev/null || break; sleep 5; done
  [ $up = 1 ] || { echo "FATAL: vLLM $2 did not start"; tail -25 $LOG/vllm-$SLURM_JOB_ID-$MODE-${2//\//_}.log; exit 1; }
}
unserve() { pkill -P $VPID 2>/dev/null; kill $VPID 2>/dev/null; wait $VPID 2>/dev/null; sleep 10; VPID=""; }
trap '[ -n "$VPID" ] && { pkill -P $VPID 2>/dev/null; kill $VPID 2>/dev/null; }' EXIT
thesis() { module load miniconda CUDA/12.8.0 >/dev/null 2>&1; source activate $P/envs/thesis; }
vlmenv() { source $P/envs/vlm/bin/activate; export LD_LIBRARY_PATH=$P/envs/thesis/lib:${LD_LIBRARY_PATH:-}; }
cd $CODE/pipeline; rc=0; S0=$(date +%s)
case $MODE in
  a)
    export NAMING_MODEL=Qwen/Qwen3-VL-8B-Instruct
    serve Qwen/Qwen3-VL-8B-Instruct Qwen/Qwen3-VL-8B-Instruct 0.45 16384 5
    ( thesis; python -u -m eval.frozen_gpu names8b --root $ROOT --caps $CAPS ) || rc=$?
    unserve
    ( thesis; python -u -m eval.frozen_gpu dump --root $ROOT --caps $CAPS ${NOORACLE:+--no-oracle} ) || rc=$?
    ;;
  b)
    ( vlmenv; python -u -m eval.frozen_gpu a5-embed --root $ROOT --caps $CAPS --siglip $S/name3d/models/siglip2_so400m --vocab $S/name3d/b0/vocab.json ) || rc=$?
    serve $S/name3d/models/minicpmv46 mcpm 0.45 20000 6
    ( vlmenv; python -u -m eval.frozen_gpu a5-vlm --root $ROOT --caps $CAPS ) || rc=$?
    unserve
    ( thesis; python -u -m eval.frozen_gpu dumpb --root $ROOT --caps $CAPS ) || rc=$?
    ;;
  kfb)
    export NAMING_MODEL=Qwen/Qwen3-VL-8B-Instruct
    serve Qwen/Qwen3-VL-8B-Instruct Qwen/Qwen3-VL-8B-Instruct 0.45 16384 5
    ( thesis; python -u -m eval.frozen_run price --root $ROOT --arms "${ARMS:-CAP,FROZEN1}" ${CAPARG:-} ) || rc=$?
    unserve
    ;;
  mprice)   # family M price stage: the copied kcal cache answers every name the automatic arms priced; a name that only the M order produces is asked of the shipped LLM fallback here
    export NAMING_MODEL=Qwen/Qwen3-VL-8B-Instruct
    serve Qwen/Qwen3-VL-8B-Instruct Qwen/Qwen3-VL-8B-Instruct 0.45 16384 5
    ( thesis; python -u -m eval.famm_run price --root $ROOT --arms "${ARMS:-CAP,FROZEN1}" ${CAPARG:-} ) || rc=$?
    unserve
    ;;
  *) echo "unknown MODE $MODE"; exit 2;;
esac
echo "$(date -Is) vrs_gpu ${SLURM_JOB_ID:-} MODE=$MODE rc=$rc wall $(( $(date +%s) - S0 ))s root $ROOT caps $CAPS gpu $(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)" >> $V/STATUS.log
exit $rc
