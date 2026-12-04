#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000,gpu_h100,gpu_h200
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=80G
#SBATCH --time=04:00:00
#SBATCH --job-name=frz_gpu
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/frozen/logs/%x-%A.out
# FROZEN-1 GPU stages (eval.frozen_gpu).  MODE:
#   a    shipped 8B namer (vLLM Qwen3-VL-8B) on the prep crops, then the SAM 3 dumps (generic + 8B names + oracle names for the diagnostic arms + aux)
#   b    A5: SigLIP 2 retrieval over the bundle crops, MiniCPM-V 4.6 closed-list choice (vLLM), then the SAM 3 dump of the A5 names (pass B)
#   kfb  kcal fallback (shipped LLM ingredient breakdown, vLLM Qwen3-VL-8B) for the items the nutrition table cannot price: eval.frozen_run price
#   real the whole chain for the real scans (ROOT/lists/R.txt; prep, names8b, dump, lift-a, bundle, A5, pass-B dump, run BASE + FROZEN1, price); use --time=06:00:00
#   env: CODE  ROOT  MODE  [CAPS (default T0,T2)]  [ARMS (kfb)]  [CAPARG]  [NODRACLE=1: dump without the oracle-name prompts (real scans have no GT)]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ROOT=${ROOT:?}; MODE=${MODE:?}; CAPS=${CAPS:-T0,T2}; LOG=$S/frozen/logs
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
    ( thesis; python -u -m eval.frozen_run price --root $ROOT --arms "${ARMS:-BASE,CAP,SEG,FROZEN1,ORN_T0,ORN_T2,GTM_T0,GTM_T2}" ${CAPARG:-} ) || rc=$?
    unserve
    ;;
  real)   # the whole chain for the real scans (list ROOT/lists/R.txt, cap R): BASE and FROZEN1 only, no GT anywhere
    export NAMING_MODEL=Qwen/Qwen3-VL-8B-Instruct
    ( thesis; export CODE ROOT; python -u -m eval.frozen_run prep --root $ROOT --caps R ) || rc=$?
    serve Qwen/Qwen3-VL-8B-Instruct Qwen/Qwen3-VL-8B-Instruct 0.45 16384 5
    ( thesis; python -u -m eval.frozen_gpu names8b --root $ROOT --caps R ) || rc=$?
    unserve
    ( thesis; python -u -m eval.frozen_gpu dump --root $ROOT --caps R --no-oracle ) || rc=$?
    ( thesis; python -u -m eval.frozen_run lift-a --root $ROOT --caps R; python -u -m eval.frozen_run bundle --root $ROOT --caps R ) || rc=$?
    ( vlmenv; python -u -m eval.frozen_gpu a5-embed --root $ROOT --caps R --siglip $S/name3d/models/siglip2_so400m --vocab $S/name3d/b0/vocab.json ) || rc=$?
    serve $S/name3d/models/minicpmv46 mcpm 0.45 20000 6
    ( vlmenv; python -u -m eval.frozen_gpu a5-vlm --root $ROOT --caps R ) || rc=$?
    unserve
    ( thesis; python -u -m eval.frozen_gpu dumpb --root $ROOT --caps R ) || rc=$?
    ( thesis; python -u -m eval.frozen_run run --root $ROOT --arms "${ARMS:-BASE,FROZEN1}" --cap R ) || rc=$?
    export NAMING_MODEL=Qwen/Qwen3-VL-8B-Instruct
    serve Qwen/Qwen3-VL-8B-Instruct Qwen/Qwen3-VL-8B-Instruct 0.45 16384 5
    ( thesis; python -u -m eval.frozen_run price --root $ROOT --arms "${ARMS:-BASE,FROZEN1}" --cap R ) || rc=$?
    unserve
    ;;
  *) echo "unknown MODE $MODE"; exit 2;;
esac
echo "$(date -Is) frz_gpu ${SLURM_JOB_ID:-} MODE=$MODE rc=$rc wall $(( $(date +%s) - S0 ))s root $ROOT caps $CAPS" >> $S/frozen/STATUS.md
exit $rc
