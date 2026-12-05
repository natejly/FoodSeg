#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --job-name=c2_ctl
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=23:00:00
#SBATCH --requeue
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/%x-%j.out
# CONFIRM-2: the unattended CONTROLLER of the whole set (docs/CONFIRM2_CAPTURE.md; model: traincap_ctl.sh, which it extends by the generation chain and by three captures per scene).  A CPU job; every decision is derived from the queue and from
# files, so it can be requeued / restarted at any time.   submit:  export CODE=$S/seal2/code_<sha8>; sbatch --dependency=afterany:<train controller> --export=ALL $CODE/scripts/bouchet/c2_ctl.sh          (DRY=1: log the decisions of one cycle, change nothing)
#   at start it STARTS the generation chain (scripts/bouchet/c2_ngctl.sh start: array c2_gen + finisher c2_fin, clones of the nightgen2 chain, targets in $ND/config.env) unless its target is reached or a STOP file exists; every INTERVAL s it
#   (a) refreshes the manifest snapshot of the live generation manifest (eval.seal2cap snapshot) and derives the state: accepted plate scenes, scans / dead markers / QA records / variants of the three captures T2, rep2, rep3;
#   (b) submits render waves (job name c2_render, nice 200, at most MAX_RENDER_TASKS = 12 tasks alive, throttle <= 12): a worker claims (scene, capture) pairs scene by scene in the plan's queue order, waits for new scenes while the generation is alive;
#   (c) gives the other tracks PRIORITY: while a GPU job of another track is pending for the GPU partitions this set uses (gpu_rtx6000 / gpu_h100) with the reason Resources / Priority / QOS..., the render throttle and the c2_gen
#       throttle drop to THROTTLE_LOW / NG2_THROTTLE_LOW after 2 min, the render workers yield after 25 min (state/YIELD); both are undone after 10 min without such a waiting job;
#   (d) keeps the GPU-hour account of MY jobs (c2_gen + c2_render tasks from sacct since the first start, never below the per-scene seconds; sacct hours include the start-up and the idle waits of the workers, so they run above the work estimate of about 174 GPU-h):
#       RUNAWAY guards, not a throttle: at GPU_H_STOP_GEN (270) the generation is stopped (STOP file: scenes in flight finish), at GPU_H_BUDGET (320) the
#       render arrays are cancelled;
#   (e) runs ONE variants -> QA -> lists chain at a time (the first as soon as the first scan exists, then whenever >= INTERMEDIATE_MIN_VAR scans lack variants), and ONE final chain once the generation chain has ended (its target is reached or the
#       STOP file exists, no c2_gen / c2_fin job for 2 cycles), every accepted scene has all three captures or dead markers and no render task is alive;
#   (f) retries a dead capture once when the reason is infrastructure, else leaves it dead and listed; restarts a generation chain that died before its target (at most 3 times).
#   exit: $OUT/ctl/DONE (one line; first word COMPLETE = FINAL_OK and at least the target number of scenes pass all four captures; SHORTFALL = consistent but fewer; anything else is a failure and ALSO writes $OUT/FAILED), $OUT/ctl/state.txt (snapshot of
#   the last cycle), $OUT/ctl/ctl.log.  After 22.5 h it hands over WITHOUT DONE to its successor (submitted at start with --dependency=afterany, cancelled at a real ending).  It never touches the first sealed set's trees ($S/nightgen2,
#   $S/confirmcap, $S/frozen) or any other set; SEALED: no image is produced or opened.
# times: EST (cluster clock) / CST (workstation)
set -uo pipefail
export LC_ALL=C
P=${C2_P:-/nfs/roberts/project/cpsc4900/cpsc4900_njl36}; S=${C2_S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
CODE=${CODE:?}; OUT=${OUT:-$S/seal2}; ND=${ND:-$OUT/ng}; PLAN=${PLAN:-$OUT/plan}; QUEUE=${QUEUE:-$PLAN/queue.jsonl}; MANIFEST=${MANIFEST:-$OUT/manifest_c2.jsonl}; LIVE=${LIVE_MANIFEST:-$ND/manifest.jsonl}
case "$OUT" in $S/seal2|$S/seal2/*) ;; *) echo "REFUSED: OUT must be under $S/seal2"; exit 2;; esac
DRY=${DRY:-0}; INTERVAL=${INTERVAL:-180}
THROTTLE_MAX=${THROTTLE_MAX:-12}; THROTTLE_LOW=${THROTTLE_LOW:-3}; NG2_THROTTLE=${NG2_THROTTLE:-6}; NG2_THROTTLE_LOW=${NG2_THROTTLE_LOW:-3}
GPU_H_STOP_GEN=${GPU_H_STOP_GEN:-270}; GPU_H_BUDGET=${GPU_H_BUDGET:-320}; MAX_RENDER_TASKS=${MAX_RENDER_TASKS:-12}
CTL=$OUT/ctl; [ "$DRY" = 1 ] && CTL=$OUT/ctl_dry
mkdir -p $CTL/retried $OUT/logs $OUT/state $OUT/lists
MYJOB=${SLURM_JOB_ID:-0}
for v in $(compgen -e | grep '^SLURM_'); do unset "$v"; done        # a job submitted from a job must not inherit this job's allocation variables
export NG2_TAG=""                                                   # the generation chain's real root (c2_ngctl.sh / c2_lib.sh: $OUT/ng), not a dry-run tag
cst() { TZ=America/Chicago date "$@"; }
T_EXIT=$(( $(date +%s) + ${EXIT_AFTER_S:-81000} ))          # 22.5 h
PRIO_LOWER_S=${PRIO_LOWER_S:-120}; PRIO_YIELD_S=${PRIO_YIELD_S:-1500}; PRIO_CLEAR_S=${PRIO_CLEAR_S:-600}; YIELD_MAX_S=${YIELD_MAX_S:-10800}; INTERMEDIATE_MIN_VAR=${INTERMEDIATE_MIN_VAR:-6}; POST_GAP_S=${POST_GAP_S:-600}; WAVE_GAP_S=${WAVE_GAP_S:-240}; SACCT_GAP_S=${SACCT_GAP_S:-600}; GEN_QUIET_NEEDED=${GEN_QUIET_NEEDED:-2}; GEN_RESTARTS_MAX=${GEN_RESTARTS_MAX:-3}
INFRA_RE='time limit|timed out|timeout|node.?fail|cuda|optix|out of memory|oom|no space|stale file|input/output|connection|killed|cancel|preempt|gpu|device|nfs|cannot allocate|resource temporarily|transport endpoint|bus error'
log() { printf '%s EST / %s CST  %s\n' "$(date '+%F %T')" "$(cst +%T)" "$*" | tee -a $CTL/ctl.log; }
run() { if [ "$DRY" = 1 ]; then log "DRY would run: $*"; return 0; else "$@"; fi; }

module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export C2_OUT=$OUT C2_ND=$ND C2_PLAN=$PLAN PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline
[ -f $OUT/state/t_start ] || { [ "$DRY" = 1 ] || date '+%Y-%m-%dT%H:%M:%S' > $OUT/state/t_start; }
SACCT_FROM=${SACCT_FROM:-$(cat $OUT/state/t_start 2>/dev/null || date '+%Y-%m-%dT%H:%M:%S')}
log "controller start job $MYJOB code $(cat $CODE/COMMIT) dry=$DRY interval=${INTERVAL}s render tasks <= $MAX_RENDER_TASKS throttle low $THROTTLE_LOW; GPU-h: stop generation at $GPU_H_STOP_GEN, cancel renders at $GPU_H_BUDGET; GPU account since $SACCT_FROM; hard exit $(cst -d @$T_EXIT '+%F %T') CST"
rm -f $CTL/DONE; [ "$DRY" = 1 ] || rm -f $OUT/FAILED
if [ "$DRY" != 1 ] && [ ! -e $OUT/DO_NOT_SCORE ]; then      # the marker the final check requires (the same sentence as COORDINATION.md)
  printf '%s\n' "CONFIRM-2 scenes (s996000-s997999) are sealed test data: no pipeline run and no reading of pipeline output on them until a pre-registration is sealed by MAIN." "(written by c2_ctl.sh at its start because it was missing; see docs/CONFIRM2_CAPTURE.md)" > $OUT/DO_NOT_SCORE
fi
if ! sbatch --test-only --account=cpsc4900 --partition=day --wrap=true > $CTL/selftest.out 2>&1; then
  log "SELF-TEST FAILED: sbatch from inside a job does not work: $(tail -n 2 $CTL/selftest.out | tr '\n' ' ')"; echo "CONTROLLER_CANNOT_SUBMIT $(date '+%F %T') EST" > $CTL/DONE; [ "$DRY" = 1 ] || echo "CONTROLLER_CANNOT_SUBMIT" > $OUT/FAILED; exit 1
fi
log "self-test: sbatch works inside the controller job"

listvar() { find -L $OUT/var/$1/$2 -mindepth 2 -maxdepth 2 -name gt.json 2>/dev/null | awk -F/ '{print $(NF-1)}' | grep -E '^s99[67][0-9]{3}$' | sort; }
sumget() { grep -m1 "^ \"$1\":" $OUT/lists/confirm2cap_summary.json 2>/dev/null | sed -E 's/.*: *([0-9]+).*/\1/'; }
lines() { wc -l < "$1" | tr -d ' '; }
gpu_h_render_s() { awk -F'\t' '{s+=$4} END{printf "%.2f", s/3600}' $OUT/state/render_times.tsv 2>/dev/null || echo 0.00; }
gpu_h_gen_s() { cat $ND/state/gen/s99[67]*.json 2>/dev/null | grep -o '"secs": [0-9]*' | awk '{s+=$2} END{printf "%.2f", s/3600}'; }
GH_SACCT=""; LAST_SACCT=0
gpu_account() {              # GPU hours of MY jobs: sacct elapsed of c2_gen + c2_render tasks since the first start (1 GPU each); fallback: per-scene seconds.  Sets GH_GEN, GH_REN, GH.
  local now=$(date +%s) out
  if [ $((now - LAST_SACCT)) -ge $SACCT_GAP_S ] || [ -z "$GH_SACCT" ]; then
    LAST_SACCT=$now
    out=$(timeout 60 sacct -n -P -X --name=c2_gen,c2_render -S $SACCT_FROM -o JobName,Elapsed 2>/dev/null) && \
      GH_SACCT=$(echo "$out" | awk -F'|' '{gsub(/ /,"",$2); n=split($2,a,"-"); t=(n==2)?a[2]:a[1]; d=(n==2)?a[1]:0; m=split(t,b,":"); s=(m==3)?b[1]*3600+b[2]*60+b[3]:b[1]*60+b[2]; s+=d*86400; if ($1=="c2_gen") g+=s; else r+=s} END{printf "%.2f %.2f", g/3600, r/3600}')
  fi
  local sg=$(gpu_h_gen_s) sr=$(gpu_h_render_s)      # the per-scene seconds are a lower bound of what sacct reports: the larger of the two counts, so an empty sacct answer cannot hide the spending
  if [ -n "$GH_SACCT" ]; then GH_GEN=$(awk -v a=${GH_SACCT% *} -v b=$sg 'BEGIN{printf "%.2f", (a>b)?a:b}'); GH_REN=$(awk -v a=${GH_SACCT#* } -v b=$sr 'BEGIN{printf "%.2f", (a>b)?a:b}'); else GH_GEN=$sg; GH_REN=$sr; fi
  GH=$(awk -v a=$GH_GEN -v b=$GH_REN 'BEGIN{printf "%.2f", a+b}')
}
gen_alive() { echo "$SQ" | awk -F'|' '$2=="c2_gen" || $2=="c2_fin"' | grep -q .; }
gen_target_reached() { grep -qx confirm $ND/sets_done 2>/dev/null; }
GEN_GAVE_UP=0
queue_exhausted() {           # every queue line is claimed, nothing is in flight, waiting for a retry or for the finisher: the chain cannot produce more
  local nl nc nr ni=0 nrdy=0 c b f
  nl=$(grep -c '"sid"' $QUEUE 2>/dev/null); nc=$(ls $ND/state/claims 2>/dev/null | grep -c '\.a0$'); nr=$(ls $ND/state/retry 2>/dev/null | wc -l)
  for c in $ND/state/claims/*; do [ -d "$c" ] || continue; b=$(basename $c); [ -e $ND/state/gen/$b.json ] || ni=$((ni+1)); done
  for f in $ND/state/ready/*; do [ -e "$f" ] || continue; b=$(basename $f); [ -e $ND/state/fin/$b ] || nrdy=$((nrdy+1)); done
  [ "${nl:-0}" -gt 0 ] && [ "${nc:-0}" -ge "${nl:-0}" ] && [ "${nr:-1}" -eq 0 ] && [ $ni -eq 0 ] && [ $nrdy -eq 0 ]
}
gen_finished() { gen_target_reached || [ -e $ND/STOP ] || [ "$GEN_GAVE_UP" = 1 ]; }          # the chain ends by itself at its target; the STOP file is the GPU-budget / quota stop; GAVE_UP = restarts used up
refresh() {
  python -m eval.seal2cap snapshot --src $LIVE --dst $MANIFEST > $CTL/snapshot.last 2>>$CTL/ctl.err || return 1
  python -m eval.seal2cap rows --manifest $MANIFEST --queue $QUEUE --out-file $CTL/rows.tsv 2>>$CTL/ctl.err || return 1
  cut -f1 $CTL/rows.tsv | sort > $CTL/acc.txt
  local a
  for a in T2 rep2 rep3; do
    find $OUT/$a/scans -mindepth 2 -maxdepth 2 -name gt.json 2>/dev/null | awk -F/ '{print $(NF-1)}' | grep -E '^s99[67][0-9]{3}$' | sort > $CTL/scans_$a.txt
    ls $OUT/state/dead 2>/dev/null | sed -n "s/^${a}_\(.*\)\.json\$/\1/p" | sort > $CTL/dead_$a.txt
    sort -u $CTL/scans_$a.txt $CTL/dead_$a.txt | comm -12 - $CTL/acc.txt > $CTL/resolved_$a.txt
    comm -23 $CTL/acc.txt $CTL/resolved_$a.txt > $CTL/backlog_$a.txt
    find $OUT/state/claims -mindepth 1 -maxdepth 1 -type d -name "${a}_*" -mmin -75 2>/dev/null | sed -n "s|.*/${a}_||p" | sort > $CTL/claims_live_$a.txt
    comm -23 $CTL/backlog_$a.txt $CTL/claims_live_$a.txt > $CTL/unclaimed_$a.txt
  done
  sort -u $CTL/backlog_T2.txt $CTL/backlog_rep2.txt $CTL/backlog_rep3.txt > $CTL/backlog.txt
  cat $CTL/unclaimed_T2.txt $CTL/unclaimed_rep2.txt $CTL/unclaimed_rep3.txt > $CTL/unclaimed.txt
  local v l
  for v in v3b_nom v3b_high; do for l in stock T2 rep2 rep3; do listvar $v $l > $CTL/var_${v}_$l.txt; done; done
  : > $CTL/var_missing.txt
  for l in T2 rep2 rep3; do comm -23 $CTL/scans_$l.txt <(comm -12 $CTL/var_v3b_nom_$l.txt $CTL/var_v3b_high_$l.txt) >> $CTL/var_missing.txt; done
  sort -u $CTL/scans_T2.txt $CTL/scans_rep2.txt $CTL/scans_rep3.txt | comm -23 - <(comm -12 $CTL/var_v3b_nom_stock.txt $CTL/var_v3b_high_stock.txt) >> $CTL/var_missing.txt
  sort -u $CTL/var_missing.txt -o $CTL/var_missing.txt
  ls $OUT/qa 2>/dev/null | sed -n 's/\.json$//p' | sort > $CTL/qa_T2.txt
  comm -23 $CTL/resolved_T2.txt $CTL/qa_T2.txt > $CTL/qa_missing.txt
  for a in rep2 rep3; do
    ls $OUT/qa_rep/$a 2>/dev/null | sed -n 's/\.json$//p' | sort > $CTL/qa_$a.txt
    comm -12 $CTL/resolved_$a.txt $CTL/resolved_T2.txt | comm -23 - $CTL/qa_$a.txt | sed "s/^/$a /" >> $CTL/qa_missing.txt
  done
  sort -u $CTL/qa_missing.txt -o $CTL/qa_missing.txt
  return 0
}

retry_dead_infra() {          # (f) retry once when the reason is infrastructure; the decision is recorded either way
  local f b rc reason class
  for f in $OUT/state/dead/*.json; do
    [ -f "$f" ] || continue
    b=$(basename "$f" .json); [ -e $CTL/retried/$b ] && continue
    rc=$(sed -n 's/^ *"rc": *\(-\{0,1\}[0-9]*\).*/\1/p' "$f" | head -1); reason=$(sed -n 's/^ *"reason": *"\(.*\)",\{0,1\}$/\1/p' "$f" | head -1)
    if [ "$rc" = "-1" ]; then class=deterministic
    elif echo "$rc" | grep -qE '^(124|137|143|139|-9|-15)$'; then class=infra
    elif echo "$reason" | grep -qiE "$INFRA_RE"; then class=infra
    else class=deterministic; fi
    echo "$class rc=$rc $reason" > $CTL/retried/$b
    if [ "$class" = infra ]; then run rm -rf "$f" $OUT/state/fails/$b $OUT/state/claims/$b; log "dead $b (rc=$rc: ${reason:0:120}) is infrastructure: retry ONCE"
    else log "dead $b (rc=$rc: ${reason:0:120}) is not infrastructure: left dead, listed"; fi
  done
}

lists_stale() {               # 0 when the lists are not an up-to-date function of the QA records and the accepted scenes (the completion test: the final check itself verifies variants and QA of the LISTED scenes)
  local sj=$OUT/lists/confirm2cap_summary.json newest
  [ -f $sj ] || return 0
  newest=$(ls -t $OUT/qa/*.json $OUT/qa_rep/rep2/*.json $OUT/qa_rep/rep3/*.json 2>/dev/null | head -1)
  [ -n "$newest" ] && [ "$newest" -nt $sj ] && return 0
  [ "$(sumget n_accepted_plate_confirm)" = "$(lines $CTL/acc.txt)" ] || return 0
  return 1
}
QX=0; GEN_START_PENDING=0; LAST_POST=0; STALL=0; N_FINAL=0; N_POSTS=0; LAST_WAVE=0; N_WAVES=0; ATT=""; FINAL_SUBMITTED=0; UNCL_CYCLES=0; GEN_QUIET=0; GEN_DEAD_CYCLES=0; GEN_RESTARTS=0; GEN_STOPPED_BY_BUDGET=0; NEXT=""
submit_post() {               # $1 shards, $2 label, $3 final (0/1)
  local o=$CTL/post_$(date +%s).out
  if [ "$DRY" = 1 ]; then log "DRY would submit the post chain (NORENDER=1 NSHARD=$1 FINAL=$3, $2)"; return 0; fi
  CODE=$CODE OUT=$OUT NSHARD=$1 NORENDER=1 FINAL=$3 bash $CODE/scripts/bouchet/c2_chain.sh > $o 2>&1
  if [ -f $CTL/var_missing_at_submit.txt ] && [ "$(comm -12 $CTL/var_missing_at_submit.txt $CTL/var_missing.txt | wc -l)" -gt 0 ]; then STALL=$((STALL+1)); else STALL=0; fi
  [ $STALL -ge 3 ] && ATT="3 post chains in a row left the same scans without variants: $(comm -12 $CTL/var_missing_at_submit.txt $CTL/var_missing.txt | head -3 | tr '\n' ' ')"
  cp $CTL/var_missing.txt $CTL/var_missing_at_submit.txt
  if grep -q '^lists \|^finalize ' $o; then log "post chain ($2, $1 shards, final=$3): $(tr '\n' ';' < $o | cut -c1-260)"; LAST_POST=$(date +%s); N_POSTS=$((N_POSTS+1)); return 0; fi
  log "post chain submission FAILED ($2): $(tail -n 3 $o | tr '\n' ';' | cut -c1-300)"; ATT="post chain submission failed"; return 1
}
submit_wave() {               # $1 tasks, $2 throttle
  local n=$1 th=$2 J
  if [ "$DRY" = 1 ]; then log "DRY would submit a render array of $n tasks (throttle $th, nice 200)"; return 0; fi
  J=$(CODE=$CODE OUT=$OUT ND=$ND PLAN=$PLAN ARMS="T2 rep2 rep3" MANIFEST=$MANIFEST LIVE_MANIFEST=$LIVE sbatch --parsable --export=ALL --nice=200 --array=0-$((n-1))%$th $CODE/scripts/bouchet/c2_render.sbatch 2>&1)
  case "$J" in [0-9]*) log "render wave $((N_WAVES+1)): array $J of $n tasks (throttle $th, nice 200)"; N_WAVES=$((N_WAVES+1)); LAST_WAVE=$(date +%s);;
               *) log "render wave submission FAILED: $J"; ATT="render wave submission failed";; esac
}
set_throttle() {              # $1 throttle for every c2_render array that still has pending tasks, $2 throttle of the c2_gen array (restored to NG2_THROTTLE)
  local id
  for id in $(echo "$SQ" | awk -F'|' '$2=="c2_render" && $3=="PENDING" {split($1,a,"_"); print a[1]}' | sort -u); do
    run scontrol update JobId=$id ArrayTaskThrottle=$1 && log "ArrayTaskThrottle of render array $id set to $1"
  done
  for id in $(echo "$SQ" | awk -F'|' '$2=="c2_gen" && $3=="PENDING" {split($1,a,"_"); print a[1]}' | sort -u); do
    run scontrol update JobId=$id ArrayTaskThrottle=$2 && log "ArrayTaskThrottle of the generation array $id set to $2"
  done
}
start_generation() {          # (re)start the generation chain: idempotent (only submits what is not queued); never when the target is reached or a STOP file exists
  if [ ! -f $ND/config.env ]; then ATT="no $ND/config.env: the CONFIRM-2 plan was not prepared"; log "$ATT"; return 1; fi
  if gen_finished; then log "generation chain: target reached or STOP file present, not started"; return 0; fi
  if gen_alive; then log "generation chain: a c2_gen / c2_fin job is queued or running, not started again"; return 0; fi
  if [ "$DRY" = 1 ]; then log "DRY would run: c2_ngctl.sh start"; return 0; fi
  log "generation chain start: $(env -u PYTHONPATH -u LC_ALL bash $CODE/scripts/bouchet/c2_ngctl.sh start 2>&1 | tr '\n' ';' | cut -c1-300)"      # the first set's chain was started from a login shell: the controller's own PYTHONPATH / LC_ALL are not passed on
}
finish() {                    # $1 status word
  local line="$1 $(date '+%F %T') EST / $(cst '+%F %T') CST accepted=$(lines $CTL/acc.txt) t2=$(lines $CTL/scans_T2.txt) rep2=$(lines $CTL/scans_rep2.txt) rep3=$(lines $CTL/scans_rep3.txt) dead=$(( $(lines $CTL/dead_T2.txt) + $(lines $CTL/dead_rep2.txt) + $(lines $CTL/dead_rep3.txt) )) backlog=$(lines $CTL/backlog.txt) var_missing=$(lines $CTL/var_missing.txt) qa_missing=$(lines $CTL/qa_missing.txt) all4=$(sumget n_all4) primary=$(sumget n_primary) pending=$(sumget n_pending) gpu_h=$GH (gen $GH_GEN, render $GH_REN)"
  echo "$line" > $CTL/DONE; log "DONE: $line"
  [ "$DRY" = 1 ] || { { [ "$1" = COMPLETE ] || echo "$line" > $OUT/FAILED; }; [ -n "$NEXT" ] && scancel $NEXT 2>/dev/null; }
  echo "- $(date '+%F %T') EST ($(cst '+%T') CST) [ctl] $line" >> $OUT/STATUS.md
}

valid_job() { [[ "$1" =~ ^[0-9]+$ ]]; }
sq_try() {                    # squeue that is retried: a FAILING squeue (scheduler outage) is "unknown", never "nothing queued" (an empty answer then would start a second chain / controller)
  local i o
  for i in 1 2 3 4 5; do o=$(timeout 60 squeue "$@" 2>/dev/null) && { printf '%s' "$o"; [ -n "$o" ] && echo; return 0; }; sleep 5; done
  return 1
}
submit_successor() {          # prints the job id of a new successor controller (continues after this job ends; cancelled at a real ending), or nothing
  local j; j=$(sbatch --parsable --export=ALL --dependency=afterany:$MYJOB --begin=now+60 --job-name=c2_ctl $CODE/scripts/bouchet/c2_ctl.sh 2>&1)
  if valid_job "$j"; then echo "$j"; else log "successor controller submission FAILED: ${j:0:200}" >&2; fi
}
handover_or_fail() {          # after 22.5 h: the successor continues (no DONE marker); no successor possible = a visible failure ending, never a silent stall
  if ! valid_job "$NEXT" && [ "$DRY" != 1 ]; then NEXT=$(submit_successor); fi
  if valid_job "$NEXT" || [ "$DRY" = 1 ]; then
    log "22.5 h used: handing over to the successor controller $NEXT (no DONE marker; the set is not finished)"; echo "- $(date '+%F %T') EST [ctl] handover to $NEXT at $(lines $CTL/acc.txt) accepted scenes" >> $OUT/STATUS.md; return 0
  fi
  finish "HANDOVER_FAILED"; return 0
}
# one successor at a time (a requeued controller keeps its job id: do not submit a second one)
if [ "$DRY" != 1 ]; then
  if PEND=$(sq_try -h -u $USER -n c2_ctl -t PD -o %i); then
    NEXT=$(echo "$PEND" | head -1)
    if [ -z "$NEXT" ]; then
      NEXT=$(submit_successor); if valid_job "$NEXT"; then log "successor controller submitted: $NEXT (continues after this job ends, cancelled at a real ending)"; else NEXT=""; ATT="no successor controller could be submitted: a hand-over after 22.5 h is not possible until the next cycle retries"; fi
    else log "a pending successor controller exists: $NEXT"; fi
  else ATT="squeue keeps failing: no successor controller was submitted (retried at the hand-over)"; log "$ATT"; fi
fi
SQ=""; GEN_START_PENDING=1
if SQ=$(sq_try -r -h -u $USER -o '%i|%j|%T|%M|%r|%P'); then start_generation && GEN_START_PENDING=0; else log "squeue failed: the generation start is deferred to the first cycle with a working squeue"; fi

[ -f $CTL/gen_restarts ] && GEN_RESTARTS=$(cat $CTL/gen_restarts)
[ -f $OUT/lists/FINAL_OK ] && FINAL_SUBMITTED=1                  # a final chain of a predecessor finished: the completion test (lists_stale) decides
if [ "$DRY" != 1 ]; then SQ0=$(sq_try -r -h -u $USER -o '%i|%j|%T|%M|%r|%P') && { SQ=$SQ0; set_throttle $THROTTLE_MAX $NG2_THROTTLE; }; fi          # throttles a predecessor lowered are put back; the priority rule below lowers them again when needed
ITER=0; PRIO_SINCE=0; PRIO_CLEAR_SINCE=$(date +%s); LOWERED=0; YIELDING=0; YIELD_AT=0; YIELD_EXPIRED=0; BUDGET_HIT=0; GH=0; GH_GEN=0; GH_REN=0
[ "$DRY" = 1 ] || rm -f $OUT/state/YIELD $OUT/state/STOP
while :; do
  ITER=$((ITER+1)); now=$(date +%s)
  SQ=$(squeue -r -h -u $USER -o '%i|%j|%T|%M|%r|%P' 2>/dev/null) || { log "squeue failed: cycle skipped"; sleep 60; continue; }
  if [ $GEN_START_PENDING -eq 1 ]; then start_generation && GEN_START_PENDING=0; fi
  if ! refresh; then
    N_ERR=$((${N_ERR:-0}+1)); log "state refresh failed ($N_ERR): $(tail -n 1 $CTL/ctl.err 2>/dev/null | cut -c1-200)"; [ $N_ERR -ge 5 ] && ATT="state refresh keeps failing: $(tail -n 1 $CTL/ctl.err 2>/dev/null | cut -c1-200)"
    printf 'state %s EST  controller job %s iter %s: the state refresh FAILED (%s times in a row)\n%s\n' "$(date '+%F %T')" "$MYJOB" "$ITER" "$N_ERR" "${ATT:+ATTENTION $ATT}" > $CTL/state.txt
    if [ $now -ge $T_EXIT ]; then handover_or_fail && break; fi
    sleep 60; continue
  fi
  N_ERR=0
  gpu_account
  r_run=$(echo "$SQ" | awk -F'|' '$2=="c2_render" && $3=="RUNNING"' | wc -l)
  r_pd=$(echo "$SQ" | awk -F'|' '$2=="c2_render" && $3=="PENDING"' | wc -l)
  post_alive=$(echo "$SQ" | awk -F'|' '$2 ~ /^c2_(var|qa|lists|e2o|rdy|join|final)$/' | wc -l)
  # another track's GPU job waits for the partitions this set uses FOR A GPU OR A PER-USER LIMIT (reason Resources / Priority / QOS / Assoc...): not for its dependency, an array limit, a begin time, a hold, or nodes that are down / reserved
  other_wait=$(echo "$SQ" | awk -F'|' '$3=="PENDING" && $2 !~ /^c2_/ && $6 ~ /gpu_rtx6000|gpu_h100/ && $5 ~ /^(Resources|Priority|QOS|Assoc)/' | wc -l)
  if gen_alive; then GEN_QUIET=0; GEN_ALIVE=1; else GEN_QUIET=$((GEN_QUIET+1)); GEN_ALIVE=0; fi
  acc_n=$(lines $CTL/acc.txt); bl_n=$(lines $CTL/backlog.txt); un_n=$(lines $CTL/unclaimed.txt); var_n=$(lines $CTL/var_missing.txt); qa_n=$(lines $CTL/qa_missing.txt)
  dead_n=$(( $(lines $CTL/dead_T2.txt) + $(lines $CTL/dead_rep2.txt) + $(lines $CTL/dead_rep3.txt) ))
  {
    echo "state $(date '+%F %T') EST / $(cst '+%F %T') CST  controller job $MYJOB iter $ITER"
    echo "scenes: accepted $acc_n  scans T2 $(lines $CTL/scans_T2.txt) rep2 $(lines $CTL/scans_rep2.txt) rep3 $(lines $CTL/scans_rep3.txt)  dead $dead_n  backlog $bl_n scenes (unclaimed captures $un_n)  var_missing $var_n  qa_missing $qa_n"
    echo "generation chain alive: $GEN_ALIVE (quiet cycles $GEN_QUIET, target reached $(gen_target_reached && echo yes || echo no), STOP file $([ -e $ND/STOP ] && echo yes || echo no), restarts $GEN_RESTARTS)  queue: render running $r_run pending $r_pd  post jobs $post_alive  other tracks' GPU jobs waiting $other_wait  lowered $LOWERED yielding $YIELDING  waves $N_WAVES  posts $N_POSTS final posts $N_FINAL"
    echo "GPU-hours of my jobs: $GH (generation $GH_GEN + render $GH_REN) of budget $GPU_H_BUDGET (generation stops at $GPU_H_STOP_GEN)"
    echo "lists: all4 $(sumget n_all4) primary $(sumget n_primary) pending $(sumget n_pending) of accepted $(sumget n_accepted_plate_confirm)"
    [ -n "$ATT" ] && echo "ATTENTION $ATT"
  } > $CTL/state.txt.new; mv $CTL/state.txt.new $CTL/state.txt
  [ $((ITER % 5)) -eq 1 ] && log "cycle: gen alive $GEN_ALIVE acc $acc_n scans $(lines $CTL/scans_T2.txt)/$(lines $CTL/scans_rep2.txt)/$(lines $CTL/scans_rep3.txt) dead $dead_n backlog $bl_n var_missing $var_n qa_missing $qa_n | render R $r_run PD $r_pd | post $post_alive | others waiting $other_wait | GPU-h $GH"
  [ "$dead_n" -ge 9 ] && ATT="$dead_n dead captures"

  if [ $now -ge $T_EXIT ]; then handover_or_fail; break; fi

  # ---- generation chain that died before its target: restart it (idempotent), at most GEN_RESTARTS_MAX times
  if [ $GEN_ALIVE -eq 0 ] && ! gen_finished; then
    GEN_DEAD_CYCLES=$((GEN_DEAD_CYCLES+1))
    if [ $GEN_DEAD_CYCLES -ge 2 ] && [ $GEN_RESTARTS -lt $GEN_RESTARTS_MAX ]; then GEN_RESTARTS=$((GEN_RESTARTS+1)); echo $GEN_RESTARTS > $CTL/gen_restarts; GEN_DEAD_CYCLES=0; log "no c2_gen / c2_fin job and the target is not reached: restart $GEN_RESTARTS of $GEN_RESTARTS_MAX"; start_generation; GEN_QUIET=0
    elif [ $GEN_DEAD_CYCLES -ge 2 ] && [ $GEN_RESTARTS -ge $GEN_RESTARTS_MAX ]; then GEN_GAVE_UP=1; ATT="the generation chain keeps dying before its target ($GEN_RESTARTS restarts): given up, the set is finalized with what exists (see $ND/STATUS.md)"; log "$ATT"; fi
  else GEN_DEAD_CYCLES=0; fi

  # ---- the queue is used up below the target: nothing more can be generated, stop the chain so that it ends (the set is then finalized with what exists)
  if ! gen_finished && queue_exhausted; then QX=$((QX+1)); if [ $QX -ge 2 ]; then ATT="every queue line is finished and the target is not reached: generation stopped (STOP file), the set is finalized with what exists"; log "$ATT"; run touch $ND/STOP; fi; else QX=0; fi

  # ---- (c) priority of the other tracks (render throttle and generation throttle)
  if [ $other_wait -gt 0 ]; then
    PRIO_CLEAR_SINCE=0; [ $PRIO_SINCE -eq 0 ] && PRIO_SINCE=$now
    age=$((now - PRIO_SINCE))
    if [ $age -ge $PRIO_LOWER_S ] && [ $LOWERED -eq 0 ]; then LOWERED=1; log "a GPU job of another track has waited $((age/60)) min for these GPU partitions (not for its dependency): throttles lowered (render $THROTTLE_LOW, generation $NG2_THROTTLE_LOW)"; set_throttle $THROTTLE_LOW $NG2_THROTTLE_LOW; fi
    if [ $age -ge $PRIO_YIELD_S ] && [ $YIELDING -eq 0 ] && [ $YIELD_EXPIRED -eq 0 ]; then YIELDING=1; YIELD_AT=$now; log "another track's GPU job waiting $((age/60)) min: render workers asked to yield (state/YIELD)"; run touch $OUT/state/YIELD; fi
    if [ $YIELDING -eq 1 ] && [ $((now - YIELD_AT)) -ge $YIELD_MAX_S ]; then YIELDING=0; YIELD_EXPIRED=1; ATT="yielded for 3 h to another track's GPU job that is still pending (a reason that never clears?): yield dropped, throttle stays low"; log "$ATT"; run rm -f $OUT/state/YIELD; fi
  else
    PRIO_SINCE=0; [ $PRIO_CLEAR_SINCE -eq 0 ] && PRIO_CLEAR_SINCE=$now
    if { [ $LOWERED -eq 1 ] || [ $YIELDING -eq 1 ] || [ $YIELD_EXPIRED -eq 1 ]; } && [ $((now - PRIO_CLEAR_SINCE)) -ge $PRIO_CLEAR_S ]; then
      log "no other track's GPU job waiting for 10 min: yield removed, throttles back (render $THROTTLE_MAX, generation $NG2_THROTTLE)"
      run rm -f $OUT/state/YIELD; [ $LOWERED -eq 1 ] && set_throttle $THROTTLE_MAX $NG2_THROTTLE; LOWERED=0; YIELDING=0; YIELD_EXPIRED=0
    fi
  fi

  # ---- (d) GPU budget of my jobs
  if [ "$(awk -v g=$GH -v b=$GPU_H_STOP_GEN 'BEGIN{print (g>=b)?1:0}')" = 1 ] && [ $GEN_STOPPED_BY_BUDGET -eq 0 ]; then
    GEN_STOPPED_BY_BUDGET=1; ATT="GPU-hours $GH >= $GPU_H_STOP_GEN: generation stopped (STOP file; scenes in flight finish), renders continue until $GPU_H_BUDGET"; log "$ATT"
    run touch $ND/STOP
  fi
  if [ "$(awk -v g=$GH -v b=$GPU_H_BUDGET 'BEGIN{print (g>=b)?1:0}')" = 1 ] && [ $BUDGET_HIT -eq 0 ]; then
    BUDGET_HIT=1; ATT="GPU budget reached ($GH of $GPU_H_BUDGET GPU-h): render arrays cancelled, backlog $bl_n scene(s) stay unrendered"; log "$ATT"
    run touch $OUT/state/STOP; run scancel -u $USER -n c2_render; sleep 20
    for a in T2 rep2 rep3; do      # every capture still without a scan becomes a dead capture with the reason (outcome-free), so that the lists, the final check and the ending stay well defined
      for s in $(cat $CTL/backlog_$a.txt); do
        [ -e $OUT/state/dead/${a}_$s.json ] || run bash -c "mkdir -p $OUT/state/dead && printf '{\"sid\": \"%s\", \"arm\": \"%s\", \"rc\": -1, \"reason\": \"budget stop: this capture was not rendered\", \"fails\": null}\n' $s $a > $OUT/state/dead/${a}_$s.json"
      done
    done
  fi

  # ---- (f) dead captures
  retry_dead_infra

  # ---- orphan claims: no render worker alive -> a claim without a result is dead weight (workers reclaim only claims older than 75 min)
  if [ $((r_run + r_pd)) -eq 0 ]; then
    for a in T2 rep2 rep3; do
      orph=$(comm -12 $CTL/backlog_$a.txt $CTL/claims_live_$a.txt)
      for s in $orph; do run rm -rf $OUT/state/claims/${a}_$s; done
      [ -n "$orph" ] && log "orphan claims of $a scenes without a worker released: $(echo $orph | wc -w)" && refresh
    done
  fi

  # ---- (b) render waves: one worker per two unclaimed (scene, capture) pairs, at most MAX_RENDER_TASKS alive; while the generation is alive a lone pair waits two cycles (a running worker usually takes it)
  [ "$un_n" -gt 0 ] && UNCL_CYCLES=$((UNCL_CYCLES+1)) || UNCL_CYCLES=0
  alive=$((r_run + r_pd))
  if [ $BUDGET_HIT -eq 0 ] && [ "$un_n" -gt 0 ] && [ $((now - LAST_WAVE)) -ge $WAVE_GAP_S ] && [ $YIELDING -eq 0 ] && [ $alive -lt $MAX_RENDER_TASKS ]; then
    need=$((un_n - r_pd)); [ $need -lt 0 ] && need=0
    if [ $GEN_ALIVE -eq 1 ] && [ $r_run -gt 0 ] && [ $un_n -lt 2 ] && [ $UNCL_CYCLES -lt 2 ]; then need=0; fi
    if [ "$need" -gt 0 ]; then
      k=$(( (need + 1) / 2 ))
      [ $k -gt $THROTTLE_MAX ] && k=$THROTTLE_MAX; [ $((alive + k)) -gt $MAX_RENDER_TASKS ] && k=$((MAX_RENDER_TASKS - alive))
      th=$THROTTLE_MAX; [ $LOWERED -eq 1 ] && th=$THROTTLE_LOW; [ $th -gt $k ] && th=$k
      [ $k -ge 1 ] && submit_wave $k $th
    fi
  fi

  # ---- (e) post chains (ONE at a time)
  if [ $post_alive -eq 0 ] && [ $((now - LAST_POST)) -ge $POST_GAP_S ]; then
    render_over=0
    if [ $((r_run + r_pd)) -eq 0 ] && [ $GEN_QUIET -ge $GEN_QUIET_NEEDED ] && gen_finished; then
      if [ "$bl_n" -eq 0 ] || [ $BUDGET_HIT -eq 1 ]; then render_over=1; fi
    fi
    if [ $render_over -eq 1 ]; then
      if [ $FINAL_SUBMITTED -eq 1 ] && [ -f $OUT/lists/FINAL_OK ] && ! lists_stale; then
        if grep -q '"target_met": true' $OUT/lists/FINAL_OK; then finish "COMPLETE"; else finish "SHORTFALL"; fi
        break
      fi
      if [ $FINAL_SUBMITTED -eq 1 ] && [ -f $OUT/lists/FINAL_FAILED.json ] && ! lists_stale && [ $N_FINAL -ge 3 ]; then finish "FINAL_CHECKS_FAILED"; break; fi
      if [ $N_FINAL -ge 4 ]; then finish "INCOMPLETE_AFTER_4_FINAL_CHAINS"; break; fi
      N_FINAL=$((N_FINAL+1)); FINAL_SUBMITTED=1; submit_post 16 "final #$N_FINAL" 1; sleep 30
    elif [ "$var_n" -ge $INTERMEDIATE_MIN_VAR ] || { [ $N_POSTS -eq 0 ] && [ "$var_n" -ge 1 ]; }; then submit_post 8 "intermediate, $var_n scans without variants" 0; sleep 30
    fi
  fi
  [ "$DRY" = 1 ] && { log "DRY: one cycle done"; break; }
  sleep $INTERVAL
done
log "controller exit"
exit 0
