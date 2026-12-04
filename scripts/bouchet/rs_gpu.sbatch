#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000,gpu_h100,gpu_h200
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=80G
#SBATCH --time=04:00:00
#SBATCH --job-name=rs_gpu
#SBATCH --nice=2000
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/realready/logs/%x-%A.out
# Real-session GPU stages (track MAIN/realready): the GPU stages of FROZEN-1 (eval.frozen_gpu, unchanged) for the scans of the capture tags in CAPS, one GPU job per shard.
# A copy of the relevant modes of scripts/bouchet/frz_gpu.sbatch (a sealed file, not edited) with three differences: job name rs_*, nice 2000 (behind the frz_ / fm_ / vfz_ jobs), and the
# status line goes to $ROOT/STATUS.log instead of $S/frozen/STATUS.md.  No Hugging Face token is passed: like the frozen GPU stage the job runs offline from the cached checkpoints
# (HF_HUB_OFFLINE=1, HF_HOME below).
#   MODE a    the shipped 8B namer (vLLM Qwen3-VL-8B) on the prep crops, then the SAM 3 dump (generic + 8B names + aux; no oracle prompts: real scans have no GT)
#   MODE b    A5: SigLIP 2 retrieval over the bundle crops, MiniCPM-V 4.6 closed-list choice (vLLM), then the SAM 3 dump of the A5 names (pass B)
#   MODE kfb  kcal fallback (shipped LLM ingredient breakdown, vLLM Qwen3-VL-8B) for the items the nutrition table cannot price, for the automatic root (eval.frozen_run price) and then for
#             the masks-first root (eval.famm_run price; its cache is first completed with the automatic root's answers so that both orders price a name identically)
#   A vLLM server is started only when its stage has work (`eval.realsession_remote needs`: a restart of a finished chain costs a few seconds of GPU, not minutes); an uncertain answer means work.
#   A capture tag holds scans of one mode: G.. guided (arms FROZEN1, CAP), F.. free (arms SEG, BASE).
#   env: CODE ROOT MODE CAPS (comma list, e.g. G00 or G00,F00)  [M_ROOT (kfb)]  [ARMS_G (kfb, default FROZEN1,CAP)]  [ARMS_F (kfb, default SEG,BASE)]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ROOT=${ROOT:?}; MODE=${MODE:?}; CAPS=${CAPS:?}; LOG=$S/realready/logs; ARMS_G=${ARMS_G:-FROZEN1,CAP}; ARMS_F=${ARMS_F:-SEG,BASE}; M_ROOT=${M_ROOT:-${ROOT}_m}
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OPENAI_API_KEY=EMPTY KCAL_FALLBACK_CACHE=$ROOT/kcal_cache.json
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
TAG=${MODE}_${CAPS//,/_}
VPID=""
serve() {   # model, served name, gpu mem util, max len, images
  PORT=$((8000 + (SLURM_JOB_ID + RANDOM) % 500)); export OPENAI_BASE_URL=http://localhost:$PORT/v1
  ( source $P/envs/vlm/bin/activate; export LD_LIBRARY_PATH=$P/envs/thesis/lib:${LD_LIBRARY_PATH:-} VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0
    exec vllm serve "$1" --served-model-name "$2" --port $PORT --max-model-len $4 --gpu-memory-utilization $3 --limit-mm-per-prompt "{\"image\":$5}" --max-num-seqs 64 ) > $LOG/vllm-$SLURM_JOB_ID-$TAG-${2//\//_}.log 2>&1 &
  VPID=$!
  up=0; for i in $(seq 1 480); do curl -sf http://localhost:$PORT/health >/dev/null && { up=1; break; }; kill -0 $VPID 2>/dev/null || break; sleep 5; done
  [ $up = 1 ] || { echo "FATAL: vLLM $2 did not start"; tail -25 $LOG/vllm-$SLURM_JOB_ID-$TAG-${2//\//_}.log; exit 1; }
}
unserve() { pkill -P $VPID 2>/dev/null; kill $VPID 2>/dev/null; wait $VPID 2>/dev/null; sleep 10; VPID=""; }
trap '[ -n "$VPID" ] && { pkill -P $VPID 2>/dev/null; kill $VPID 2>/dev/null; }' EXIT
thesis() { module load miniconda CUDA/12.8.0 >/dev/null 2>&1; source activate $P/envs/thesis; }
vlmenv() { source $P/envs/vlm/bin/activate; export LD_LIBRARY_PATH=$P/envs/thesis/lib:${LD_LIBRARY_PATH:-}; }
arms_for() { case $1 in G*) echo "$ARMS_G";; F*) echo "$ARMS_F";; *) echo "FROZEN1";; esac; }
needs() {   # needs WHAT: 0 = work (or unsure), 10 = nothing to do
  ( thesis; python -m eval.realsession_remote needs --root $ROOT --m-root $M_ROOT --caps $CAPS --what $1 ); local r=$?
  [ $r -ne 10 ]
}
cd $CODE/pipeline; rc=0; S0=$(date +%s)
case $MODE in
  a)
    export NAMING_MODEL=Qwen/Qwen3-VL-8B-Instruct
    if needs names8b; then
      serve Qwen/Qwen3-VL-8B-Instruct Qwen/Qwen3-VL-8B-Instruct 0.45 16384 5
      echo "stage a: namer started at +$(( $(date +%s) - S0 ))s"
      ( thesis; python -u -m eval.frozen_gpu names8b --root $ROOT --caps $CAPS ) || rc=$?
      unserve
    else echo "stage a: no scan needs the 8B namer"; fi
    echo "stage a: SAM 3 dump starts at +$(( $(date +%s) - S0 ))s"
    ( thesis; python -u -m eval.frozen_gpu dump --root $ROOT --caps $CAPS --no-oracle ) || rc=$?
    ;;
  b)
    if needs a5; then
      ( vlmenv; python -u -m eval.frozen_gpu a5-embed --root $ROOT --caps $CAPS --siglip $S/name3d/models/siglip2_so400m --vocab $S/name3d/b0/vocab.json ) || rc=$?
      echo "stage b: A5 retrieval done at +$(( $(date +%s) - S0 ))s"
      serve $S/name3d/models/minicpmv46 mcpm 0.45 20000 6
      ( vlmenv; python -u -m eval.frozen_gpu a5-vlm --root $ROOT --caps $CAPS ) || rc=$?
      unserve
    else echo "stage b: no scan needs A5"; fi
    echo "stage b: SAM 3 pass B starts at +$(( $(date +%s) - S0 ))s"
    ( thesis; python -u -m eval.frozen_gpu dumpb --root $ROOT --caps $CAPS ) || rc=$?
    ;;
  kfb)
    export NAMING_MODEL=Qwen/Qwen3-VL-8B-Instruct
    if needs price; then
    serve Qwen/Qwen3-VL-8B-Instruct Qwen/Qwen3-VL-8B-Instruct 0.45 16384 5
    echo "stage kfb: server up at +$(( $(date +%s) - S0 ))s"
    for cap in ${CAPS//,/ }; do
      ( thesis; python -u -m eval.frozen_run price --root $ROOT --arms $(arms_for $cap) --cap $cap ) || rc=$?
    done
    # the masks-first root asks only for names the automatic root's cache does not hold (same answer for the same name in both orders)
    ( thesis; python - "$ROOT/kcal_cache.json" "$M_ROOT/kcal_cache.json" <<'PY'
import json, sys, os
a, m = sys.argv[1], sys.argv[2]
ja = json.load(open(a)) if os.path.exists(a) else {"entries": {}}
jm = json.load(open(m)) if os.path.exists(m) else {"entries": {}}
ent = dict(jm.get("entries", {}))
ent.update(ja.get("entries", {}))
out = {"prompt_version": ja.get("prompt_version", jm.get("prompt_version")), "entries": dict(sorted(ent.items()))}
os.makedirs(os.path.dirname(m), exist_ok=True)
json.dump(out, open(m, "w"), indent=1, sort_keys=True)
print("kcal cache of the masks-first root:", len(ent), "entries (", len(ja.get("entries", {})), "from the automatic root )")
PY
    ) || rc=$?
    export KCAL_FALLBACK_CACHE=$M_ROOT/kcal_cache.json
    for cap in ${CAPS//,/ }; do
      ( thesis; python -u -m eval.famm_run price --root $M_ROOT --arms $(arms_for $cap) --cap $cap ) || rc=$?
    done
    unserve
    else echo "stage kfb: no item needs the LLM fallback"; fi
    ;;
  *) echo "unknown MODE $MODE"; exit 2;;
esac
echo "$(date -Is) rs_gpu ${SLURM_JOB_ID:-} MODE=$MODE rc=$rc wall $(( $(date +%s) - S0 ))s root $ROOT caps $CAPS" >> $ROOT/STATUS.log
exit $rc
