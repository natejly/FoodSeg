#!/bin/bash
#SBATCH --job-name=nm2_gpu
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000,gpu_h100
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=04:00:00
#SBATCH --nice=300
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/namer2/logs/%x-%j.out
#
# MAIN/namer2 open arms (docs/NAMER2.md 0.4: X2, N1, X1, N5), ONE job: vLLM serves Qwen3-VL-32B-Instruct-FP8 as "q32", eval.namer2_open runs the arms over the three sets, vLLM stops.
# Development data only (the spent sealed set counts as development).  Modelled on cropname_gpu.sbatch.
#   env: CODE   the tree deployed by scripts/bouchet/nm2_deploy.sh ($S/namer2/code_<sha8>)                               [required]
#        DATA   <set>/instances.jsonl of eval.namer2_data (default $S/namer2/data)      OUT   outputs (default $S/namer2/out)
#        SETS   default val,dev,sealed      ARMS   default X2,N1,X1,N5 (run in this order whatever the order given)
#        CROPS_EXTRA  more crops roots, e.g. train=<train frozen root>/bundle/T2/sam (then SETS=train)
#        LIMIT  smoke test: the first N instances of each set (use another OUT)         WORKERS  parallel calls (default 48; the server takes 64 sequences)
#   export CODE=$S/namer2/code_<sha8>; sbatch --export=ALL $CODE/scripts/bouchet/nm2_gpu.sbatch
# Crops roots (the run trees' bundle/T2/sam): val = $S/valdev/main, dev = $S/frozen/dev, sealed = $S/frozen/confirm/main.
# Result: success -> $OUT/DONE_open (one line: date, code commit, counts); any failure (pre-flight, server start, a failed or interrupted run, instances with status error) -> $OUT/FAILED_open
# (the reason) and a non-zero exit; both markers are removed at the start.  One line per stage in $S/namer2/STATUS.log.  The server is always stopped (trap).
# Re-submitting with the same OUT repeats only what is missing: finished (arm, set) files are skipped, answered calls are read from $OUT/<arm>/calls.jsonl, failed calls are asked again.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
: "${CODE:?CODE (the tree deployed by scripts/bouchet/nm2_deploy.sh) is required}"
CODE=$(readlink -f "$CODE")
DATA=${DATA:-$S/namer2/data}; OUT=${OUT:-$S/namer2/out}; SETS=${SETS:-val,dev,sealed}; ARMS=${ARMS:-X2,N1,X1,N5}; LIMIT=${LIMIT:-}; WORKERS=${WORKERS:-48}
JOB=${SLURM_JOB_ID:-0}; LOGS=$S/namer2/logs; STATUS=$S/namer2/STATUS.log
CROPS="val=$S/valdev/main/bundle/T2/sam,dev=$S/frozen/dev/bundle/T2/sam,sealed=$S/frozen/confirm/main/bundle/T2/sam${CROPS_EXTRA:+,$CROPS_EXTRA}"      # CROPS_EXTRA: e.g. train=<root>/bundle/T2/sam
mkdir -p $LOGS $OUT || exit 1
rm -f $OUT/DONE_open $OUT/FAILED_open

STAGE=start; REASON=""; VPID=""; PYPID=""; DONE=0
stage() { echo "$(date -Is) nm2_gpu $JOB $*" | tee -a $STATUS; }
marker() { local f=$1; shift; echo "$*" > $f.tmp && mv -f $f.tmp $f; }       # atomic: a waiter never reads half a line
die() { REASON="$1"; exit "${2:-1}"; }
cleanup() {                                                                 # EXIT trap: leave exactly one marker FIRST (Slurm gives ~30 s between SIGTERM and SIGKILL), then stop python and the server
  local rc=$?
  trap - EXIT
  if [ $DONE = 0 ]; then
    [ $rc = 0 ] && rc=1
    marker $OUT/FAILED_open "$(date -Is) job $JOB stage $STAGE: ${REASON:-the job ended before it finished (exit $rc)}"
    stage "FAILED at $STAGE: ${REASON:-exit $rc}"
  fi
  [ -n "$PYPID" ] && kill $PYPID 2>/dev/null
  if [ -n "$VPID" ]; then
    pkill -P $VPID 2>/dev/null; kill $VPID 2>/dev/null
    for i in 1 2 3 4 5 6 7 8 9 10; do kill -0 $VPID 2>/dev/null || break; sleep 2; done
    pkill -9 -P $VPID 2>/dev/null; kill -9 $VPID 2>/dev/null; wait $VPID 2>/dev/null
  fi
  exit $rc
}
trap cleanup EXIT
trap 'REASON="stopped by a signal (time limit or scancel) during stage $STAGE"; exit 143' TERM INT HUP

nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
stage "start commit $(cat $CODE/COMMIT 2>/dev/null) sets $SETS arms $ARMS limit ${LIMIT:-none} out $OUT node $(hostname) gpu $(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null | head -1)"
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
set +u; source $P/envs/vlm/bin/activate; set -u
export LD_LIBRARY_PATH=$P/envs/thesis/lib:${LD_LIBRARY_PATH:-}
export VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0 OPENAI_API_KEY=EMPTY PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline || die "no $CODE/pipeline"

# ---- pre-flight (before the slow model load): instance tables, crop files, lists
STAGE=check
python -u -m eval.namer2_open --check --data $DATA --crops-root "$CROPS" --sets $SETS ${LIMIT:+--limit $LIMIT} 2>&1 | tee $LOGS/check-$JOB.txt
if [ ${PIPESTATUS[0]} != 0 ]; then
  DET=$(grep -E 'PROBLEM|namer2_open:' $LOGS/check-$JOB.txt | head -3 | tr '\n' ';' | cut -c1-400)
  [ -n "$DET" ] || DET=$(tail -2 $LOGS/check-$JOB.txt | tr '\n' ';' | cut -c1-300)
  die "pre-flight check failed: $DET"
fi
stage "check ok: $(awk -F'instances=' '/^NAMER2_OPEN_CHECK set=/{split($2, a, " "); n++; s += a[1]} END{print n+0 " set(s), " s+0 " instances"}' $LOGS/check-$JOB.txt)"

# ---- vLLM
STAGE=server
PORT=$((8000 + (JOB + RANDOM) % 500)); export OPENAI_BASE_URL=http://localhost:$PORT/v1
VLOG=$LOGS/vllm-$JOB.log
vllm serve Qwen/Qwen3-VL-32B-Instruct-FP8 --served-model-name q32 --port $PORT --max-model-len 20000 --gpu-memory-utilization 0.85 \
  --limit-mm-per-prompt '{"image":6}' --max-num-seqs 64 > $VLOG 2>&1 &
VPID=$!
up=0; T0=$SECONDS
for i in $(seq 1 360); do                                                   # up to 30 min: the 32B FP8 load is slow
  curl -sf http://localhost:$PORT/health >/dev/null && { up=1; break; }
  kill -0 $VPID 2>/dev/null || break
  sleep 5
done
if [ $up != 1 ]; then
  tail -25 $VLOG
  die "vLLM did not become healthy (it exited, or was not up within 30 min); log $VLOG: $(grep -E 'Error|error' $VLOG | tail -2 | tr '\n' ';' | cut -c1-300)"
fi
stage "server up after $((SECONDS - T0))s on port $PORT (log $VLOG)"

# ---- the arms
STAGE=open
python -u -m eval.namer2_open --data $DATA --crops-root "$CROPS" --out $OUT --sets $SETS --arms $ARMS --model q32 --workers $WORKERS ${LIMIT:+--limit $LIMIT} &
PYPID=$!
wait $PYPID; rc=$?
PYPID=""
COUNTS=$(python -m eval.namer2_open --counts --out $OUT --sets $SETS --arms $ARMS 2>&1 | tail -1)
stage "open rc=$rc wall ${SECONDS}s $COUNTS"
if [ $rc = 3 ]; then
  die "eval.namer2_open exit 3: some instances have status error (server errors); the files are written, submit again with the same OUT to ask only the failed calls again. $COUNTS" 3
elif [ $rc != 0 ]; then
  die "eval.namer2_open exit $rc (see the job log of job $JOB). $COUNTS" $rc
fi
marker $OUT/DONE_open "$(date -Is) job $JOB commit $(cat $CODE/COMMIT 2>/dev/null) sets $SETS arms $ARMS${LIMIT:+ limit $LIMIT} wall ${SECONDS}s counts $COUNTS" && DONE=1
stage "DONE $OUT/DONE_open"
exit 0
