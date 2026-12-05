#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h200
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=80G
#SBATCH --time=03:00:00
#SBATCH --job-name=mfa_gpu
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/mf3d/arms/logs/%x-%A.out
# MF3D ARMS (track MAIN/mf3d-arms; DEVELOPMENT assets, NOT a test result): the FROZEN-1 GPU stages (eval.frozen_gpu / eval.frozen_run price, UNCHANGED); stage lines copied from scripts/bouchet/vfz_gpu.sbatch (MAIN/valdev;
# the family-M mode mprice dropped) with the logs and the status line under $S/mf3d/arms, the GPU type recorded in the status line, and the run-marker check.  ONE GPU TYPE for every stage of a run: the partition is set by
# mfa_all.sh on the sbatch command line (GPU_PART, default gpu_h200); the directive above is only the default.  MODE:
#   a    shipped 8B namer (vLLM Qwen3-VL-8B) on the prep crops, then the SAM 3 dumps (generic + 8B names + oracle names for the diagnostic arms + aux)
#   b    A5: SigLIP 2 retrieval over the bundle crops, MiniCPM-V 4.6 closed-list choice (vLLM), then the SAM 3 dump of the A5 names (pass B)
#   kfb  kcal fallback (shipped LLM ingredient breakdown, local vLLM Qwen3-VL-8B, NO paid API) for the items the nutrition table cannot price: eval.frozen_run price
#   env: CODE  ROOT  MODE  [CAPS (default T0,T2)]  [ARMS (kfb)]  [CAPARG]  [NOORACLE=1: NEVER set here: the ORN_* arms need the oracle prompts in the dump (frozen_run.py raises KeyError without them)]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ROOT=${ROOT:?}; MODE=${MODE:?}; CAPS=${CAPS:-T0,T2}; V=$S/mf3d/arms; LOG=$V/logs
case "$ROOT" in $S/mf3d/arms/*) ;; *) echo "FATAL: ROOT must be under $S/mf3d/arms"; exit 2;; esac
test -e "$ROOT/RUN_MARKER" || { echo "FATAL: $ROOT/RUN_MARKER missing: this job does not belong to a run of mfa_all.sh"; exit 2; }
[ -z "${NOORACLE:-}" ] || { echo "FATAL: NOORACLE must not be set for this run"; exit 2; }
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
  *) echo "unknown MODE $MODE"; exit 2;;
esac
echo "$(date -Is) mfa_gpu ${SLURM_JOB_ID:-} MODE=$MODE rc=$rc wall $(( $(date +%s) - S0 ))s root $ROOT caps $CAPS gpu $(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)" >> $V/STATUS.log
exit $rc
