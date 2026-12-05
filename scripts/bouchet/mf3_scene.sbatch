#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --job-name=mf3_scene
#SBATCH --partition=gpu_rtx6000,gpu_h100
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --nice=0
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/mf3d/logs/%x-%A_%a.out
# MF3D EASY-single (docs: pipeline/eval/mf3cap.py): ONE scene per array task (line k+1 of $ROOT/plan/ids.txt, or the k-th id of env SIDS for a canary).  Per scene, up to 2 attempts (attempt 1 = seed + 1000):
#   T0 generation (the nightgen2 worker's command, scripts/bouchet/ng2_worker.sbatch gen_one)  ->  zero-item / plan / recipe check of the stock scene  ->  mf3cap qa --arms T0 (the SAME checks and synth.qa_gate as the
#   full QA, on the stock scan alone: a failed stock scan costs no T2 / T6 render)  ->  replay T2 (--lowring T2 --from-settled)  ->  replay T6 (--lowring T6 --from-settled)  ->  mf3cap qa (synth.qa_gate on the three
#   scans + identity checks; overwrites the stock record)  ->  mf3cap variants (v3b_nom of the three, CPU)  ->  state/done/<sid>.json.
# One render at a time on the GPU; the QA and the variants are CPU work inside this job.  Any VERDICT failure (rc, no gt.json, zero items, failed gate) moves the attempt's outputs to $ROOT/rejected/<sid>.a<k>/ with reason.txt;
# the second failure writes state/dead/<sid>.json; the task exits 0 either way.  Every stage is idempotent: a re-submitted array only redoes scenes without a done / dead marker and resumes at the first
# unfinished stage of an open attempt (state/attempts/<sid>.<k>.json).  No sbatch calls here.  A stage that would not fit into the remaining wall time is not started (the scene stays open); a stage killed by its
# timeout when that timeout was cut short by the remaining wall time (< TMAX_MIN) is not a failure either (the scene stays open).
# A QA or variants step that CRASHED (mf3cap exit 3, or any exit other than 0 = pass / 1 = a failed verdict: an exception, a kill) is a bug, not a verdict on the scene: state/STOP is written (no task starts a new scene or
# attempt), nothing is rejected, the scene stays open and a resubmission (after rm state/STOP) redoes only the QA / variants.
#   env: CODE (deployed code dir), MF3_ROOT (default $S/mf3d), SIDS (canary), WALL_MIN (180), TMAX_MIN (45), MF3_LOCAL=1 + MF3_PYTHON (local tests: no module / conda / nvidia-smi)
#   stage 2a (the re-draw of scenes that failed their first two attempts): MF3_MAX_ATTEMPTS (default 2; 6 = the attempts 2 to 5 with seeds 2999, 3999, 4999, 5999 = row seed + 1000 x attempt) and MF3_REOPEN=1
#   (the task first runs `mf3cap reopen` for its scene: a DEAD scene's marker moves to state/dead_first_pass/ and the next attempt is 2; a scene that is not dead is left as it is).  Nothing else changes: the same
#   object, scale 1.0, captures and gates; the gate is not loosened.  Give such a submission a longer limit (SBATCH_TIMELIMIT, e.g. 04:30:00) and WALL_MIN to match (e.g. 270).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=${MF3_S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
CODE=${CODE:?}; ROOT=${MF3_ROOT:-$S/mf3d}; PY=${MF3_PYTHON:-python}
case "$ROOT" in $S/mf3d*) ;; *) echo "REFUSED: ROOT must be under $S/mf3d (got $ROOT)"; exit 2;; esac
K=${SLURM_ARRAY_TASK_ID:-0}
if [ -n "${SIDS:-}" ]; then SID=$(printf '%s\n' $SIDS | sed -n "$((K + 1))p"); else SID=$(sed -n "$((K + 1))p" "$ROOT/plan/ids.txt" | tr -d '[:space:]'); fi
case "$SID" in s998[0-9][0-9][0-9]) ;; *) echo "REFUSED: no EASY scene id at index $K (got '$SID'); the sealed CONFIRM-2 ids s996000-s997999 are never touched"; exit 2;; esac
JOB=${SLURM_ARRAY_JOB_ID:-${SLURM_JOB_ID:-local}}_${SLURM_ARRAY_TASK_ID:-0}
HOST=$(hostname); PART=${SLURM_JOB_PARTITION:-?}
T0=$(date +%s); WALL_MIN=${WALL_MIN:-180}; END=$((T0 + WALL_MIN * 60 - 180)); TMAX_MIN=${TMAX_MIN:-45}; MIN_STAGE_MIN=${MIN_STAGE_MIN:-8}
QUOTA_STOP_PCT=${QUOTA_STOP_PCT:-92}
LOGS=$ROOT/logs; mkdir -p "$LOGS"
trap 'exit 143' TERM
log() { echo "$(date -Is) $*"; }
mf3() { $PY -m eval.mf3cap "$@"; }
use_env() {   # synth: generator and replays; thesis: QA and variants (as ng2_worker.sbatch / ng2_fin.sbatch)
  [ "${MF3_LOCAL:-0}" = 1 ] && return 0
  source activate $P/envs/$1
}
if [ "${MF3_LOCAL:-0}" != 1 ]; then
  module load miniconda CUDA/12.8.0
  GPU=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1 | tr ' ' '_')
else
  GPU=${MF3_GPU:-none}
fi
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline || exit 2
log "mf3_scene $SID (task $K of job $JOB) on $HOST ($PART, gpu $GPU) code $(cut -c1-8 $CODE/COMMIT 2>/dev/null) root $ROOT max attempts ${MF3_MAX_ATTEMPTS:-2} reopen ${MF3_REOPEN:-0}"

quota_pct() { timeout 60 getquota 2>/dev/null | awk '$1=="roberts:scratch" && $2=="GRP" {printf "%d", 100*$3/$4; exit}'; }
if [ "${MF3_LOCAL:-0}" != 1 ]; then
  Q=$(quota_pct); log "scratch quota ${Q:-?} %"
  if [ -n "$Q" ] && [ "$Q" -ge "$QUOTA_STOP_PCT" ]; then touch "$ROOT/state/STOP"; log "scratch at $Q % >= $QUOTA_STOP_PCT: STOP written, nothing started"; exit 0; fi
fi

tmax() {   # minutes for the next stage = min(TMAX_MIN, remaining wall - 3); fails when less than MIN_STAGE_MIN is left
  local rem=$(( (END - $(date +%s)) / 60 )) t
  t=$(( rem - 3 )); [ "$t" -gt "$TMAX_MIN" ] && t=$TMAX_MIN
  [ "$t" -lt "$MIN_STAGE_MIN" ] && return 1
  echo "$t"
}

run_batch() {   # sid k arm stage -> RC SECS; returns 9 when there is no wall time left (also: killed by a timeout cut short by the wall time).  The command comes from `mf3cap cmd` (T0 = ng2 worker command, T2 / T6 = confirmcap.render_args)
  local sid=$1 k=$2 arm=$3 stage=$4 tm xtra=() t1
  tm=$(tmax) || { log "not enough wall time for $stage of $sid: the scene stays open for a resubmission"; return 9; }
  ARGS=()
  mapfile -d '' ARGS < <(mf3 cmd --row "$ROOT/plan/rows.tsv" --sid "$sid" --arm "$arm" --attempt "$k" --out "$ROOT" --code "$CODE" 2> "$LOGS/cmd_${stage}_$sid.a$k.err")
  if [ "${#ARGS[@]}" -eq 0 ]; then RC=97; SECS=0; log "mf3cap cmd refused: $(tail -n 1 "$LOGS/cmd_${stage}_$sid.a$k.err")"; return 0; fi
  [ "$arm" != T0 ] && xtra=(--render-timeout 2200)      # the batch default is 1800 s per Blender run; a 64-frame render on a slow GPU can take longer (the outer timeout is the limit)
  export TMPDIR=/tmp/mf3_${JOB}_${sid}_$stage; mkdir -p "$TMPDIR"
  log "$stage $sid a$k: python -m synth.batch (timeout ${tm}m)"
  t1=$(date +%s)
  timeout --kill-after=60 ${tm}m $PY -m synth.batch "${ARGS[@]}" ${xtra[@]+"${xtra[@]}"} > "$LOGS/${stage}_$sid.a$k.log" 2>&1
  RC=$?; SECS=$(( $(date +%s) - t1 ))
  if [ "$RC" -eq 124 ] || [ "$RC" -eq 137 ]; then pkill -u "$USER" -f "/raw/$sid( |\$)" 2>/dev/null; fi      # an orphaned Blender of the killed render must not share the GPU with the next one
  rm -rf "$TMPDIR"; unset TMPDIR                  # the QA / variant python that follows must not find a deleted TMPDIR
  log "$stage $sid a$k: rc=$RC in ${SECS}s (log $LOGS/${stage}_$sid.a$k.log)"
  # killed by `timeout` (124; 137 = after the kill, counted only when the stage ran as long as its timeout, else it was killed from outside, e.g. out of memory: a real failure) while the timeout was SHORTER than
  # TMAX_MIN because of the remaining wall time: the stage did not fail by itself, the attempt is not rejected, the scene stays open for a resubmission (the stage's partial outputs are removed when it runs again)
  if [ "$tm" -lt "$TMAX_MIN" ] && { [ "$RC" -eq 124 ] || { [ "$RC" -eq 137 ] && [ "$SECS" -ge $((tm * 60)) ]; }; }; then
    log "$stage $sid a$k: out of wall time (timeout ${tm}m < TMAX_MIN ${TMAX_MIN}m): not a failure of the attempt, the scene stays open for a resubmission"
    return 9
  fi
  return 0
}

crashed() {   # what sid k rc errfile -> 0 when rc says the QA / variants step CRASHED (mf3cap exit 3 = an exception; also any other exit but 0 = pass and 1 = a failed verdict: a kill, REFUSED): that is a bug, not a
  # verdict on the scene.  STOP is written (the quota-stop file: no task starts a new scene or attempt, see process_scene), nothing is rejected or moved, the scene stays open: a resubmission redoes only the QA / variants
  local what=$1 sid=$2 k=$3 rc=$4 err=$5 msg
  case "$rc" in 0|1) return 1;; esac
  touch "$ROOT/state/STOP"
  msg=$(tail -n 1 "$err" 2>/dev/null | cut -c1-400); [ -n "$msg" ] || msg="no error output"
  log "$what $sid a$k CRASHED (rc=$rc): $msg"
  log "STOP written ($ROOT/state/STOP): $sid is left open (nothing rejected); fix the cause, rm the STOP file and resubmit: only the QA / variants are redone"
  return 0
}

qa_stock() {   # sid k -> 0: the stock scan passed the capture QA (the SAME checks and gate as the full QA, run BEFORE the replays: a failed stock scan costs no T2 / T6 render); 1: it failed (REASON set); 9: the QA crashed
  local sid=$1 k=$2 t1 out rc
  use_env thesis
  t1=$(date +%s)
  out=$(OMP_NUM_THREADS=4 mf3 qa --arms T0 --sid "$sid" --attempt "$k" --out "$ROOT" 2> "$LOGS/qa0_$sid.a$k.err"); rc=$?
  echo "$out" > "$LOGS/qa0_$sid.a$k.log"
  use_env synth
  log "qa0 $sid a$k: rc=$rc in $(( $(date +%s) - t1 ))s: $(echo "$out" | tail -n 1)"
  if crashed qa0 "$sid" "$k" "$rc" "$LOGS/qa0_$sid.a$k.err"; then return 9; fi
  if [ "$rc" -ne 0 ]; then REASON=$(echo "$out" | tail -n 1); [ -z "$REASON" ] && REASON="qa of the stock scan failed (rc=$rc)"; return 1; fi
  return 0
}

attempt() {   # sid k -> 0: done marker written; 1: attempt failed (REASON set); 9: out of wall time or the QA / variants crashed (nothing to reject: the scene stays open)
  local sid=$1 k=$2 pair stage arm d t1 out rc R
  mf3 begin --sid "$sid" --attempt "$k" --out "$ROOT" --job "$JOB" || { REASON="cannot open attempt $k"; return 1; }
  use_env synth
  for pair in gen:T0 T2:T2 T6:T6; do
    stage=${pair%%:*}; arm=${pair##*:}
    if mf3 stage-ok --sid "$sid" --attempt "$k" --stage "$stage" --out "$ROOT"; then
      log "$stage of $sid a$k already finished: skipped"
    else
      d=$ROOT/gen; [ "$arm" != T0 ] && d=$ROOT/$arm
      rm -rf "$d/specs/$sid" "$d/raw/$sid" "$d/scans/$sid" "$d/scans/$sid.tmp" "$d/failed/$sid.log"
      run_batch "$sid" "$k" "$arm" "$stage"; rc=$?
      [ "$rc" -eq 9 ] && return 9
      R=$(mf3 record --sid "$sid" --attempt "$k" --stage "$stage" --rc "$RC" --secs "$SECS" --host "$HOST" --gpu "$GPU" --job "$JOB" --out "$ROOT") || { REASON="$R"; return 1; }
      log "$stage $sid a$k: $R"
    fi
    if [ "$arm" = T0 ]; then qa_stock "$sid" "$k"; rc=$?; [ "$rc" -ne 0 ] && return "$rc"; fi      # the stock scan is judged before any replay is rendered (also on a resume: the QA is idempotent)
  done
  use_env thesis
  t1=$(date +%s)
  out=$(OMP_NUM_THREADS=4 mf3 qa --sid "$sid" --attempt "$k" --out "$ROOT" 2> "$LOGS/qa_$sid.a$k.err"); rc=$?
  echo "$out" > "$LOGS/qa_$sid.a$k.log"
  mf3 record --sid "$sid" --attempt "$k" --stage qa --rc "$rc" --secs $(( $(date +%s) - t1 )) --host "$HOST" --gpu "$GPU" --job "$JOB" --out "$ROOT" > /dev/null
  log "qa $sid a$k: rc=$rc: $(echo "$out" | tail -n 1)"
  if crashed qa "$sid" "$k" "$rc" "$LOGS/qa_$sid.a$k.err"; then return 9; fi
  if [ "$rc" -ne 0 ]; then REASON=$(echo "$out" | tail -n 1); [ -z "$REASON" ] && REASON="qa failed (rc=$rc): $(tail -n 1 "$LOGS/qa_$sid.a$k.err")"; return 1; fi
  t1=$(date +%s)
  out=$(OMP_NUM_THREADS=2 mf3 variants --sid "$sid" --out "$ROOT" 2> "$LOGS/variants_$sid.a$k.err"); rc=$?
  echo "$out" > "$LOGS/variants_$sid.a$k.log"
  mf3 record --sid "$sid" --attempt "$k" --stage variants --rc "$rc" --secs $(( $(date +%s) - t1 )) --host "$HOST" --gpu "$GPU" --job "$JOB" --out "$ROOT" > /dev/null
  log "variants $sid a$k: rc=$rc: $(echo "$out" | tail -n 1)"
  if crashed variants "$sid" "$k" "$rc" "$LOGS/variants_$sid.a$k.err"; then return 9; fi
  if [ "$rc" -ne 0 ]; then REASON="variants failed: $(echo "$out" | grep -E 'FAILED|problem' | head -n 2 | tr '\n' ' ')$(tail -n 1 "$LOGS/variants_$sid.a$k.err")"; return 1; fi
  R=$(mf3 finish --sid "$sid" --attempt "$k" --out "$ROOT") || { REASON="$R"; return 1; }
  return 0
}

process_scene() {
  local sid=$1 step k rc n=0 maxa=${MF3_MAX_ATTEMPTS:-2} RO
  if [ "${MF3_REOPEN:-0}" = 1 ]; then
    RO=$(mf3 reopen --sid "$sid" --out "$ROOT" 2>&1) || { log "reopen of $sid refused: $RO"; return 1; }
    log "$sid: $RO"
  fi
  while [ "$n" -lt $((maxa + 2)) ]; do
    n=$((n + 1))
    if [ -e "$ROOT/state/STOP" ]; then log "STOP file present: $sid left as it is"; return 0; fi
    step=$(mf3 plan-step --sid "$sid" --out "$ROOT") || { log "plan-step failed for $sid"; return 1; }
    case "$step" in
      done) log "$sid: done marker present: skipped"; return 0;;
      dead) [ -f "$ROOT/state/dead/$sid.json" ] || mf3 dead --sid "$sid" --out "$ROOT"; log "$sid: dead (both attempts failed)"; return 0;;
      "run "*) k=${step#run };;
      *) log "unexpected plan-step output '$step'"; return 1;;
    esac
    REASON=""
    attempt "$sid" "$k"; rc=$?
    if [ "$rc" -eq 0 ]; then log "$sid: DONE (attempt $k)"; return 0; fi
    if [ "$rc" -eq 9 ]; then return 0; fi
    log "$sid: attempt $k FAILED: $REASON"
    mf3 reject --sid "$sid" --attempt "$k" --reason "$REASON" --out "$ROOT" || { log "reject failed for $sid a$k"; return 1; }
  done
  log "$sid: too many rounds, left as it is"
  return 1
}

process_scene "$SID"
log "mf3_scene $SID finished: $(mf3 plan-step --sid "$SID" --out "$ROOT" 2>/dev/null)"
exit 0
