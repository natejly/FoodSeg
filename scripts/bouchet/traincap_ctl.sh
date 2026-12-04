#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --job-name=tcap_ctl
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=23:00:00
#SBATCH --requeue
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/traincap/logs/%x-%j.out
# TRAIN capture: the unattended CONTROLLER that FOLLOWS the generation chain (docs/TRAIN_DEV.md section 3; model: valcap_ctl.sh / vrep_ctl.sh).  A CPU job; every decision is derived from the queue and from files, so it can be
# requeued / restarted at any time.   submit:  export CODE=$S/traincap/code_<sha8>; sbatch --export=ALL $CODE/scripts/bouchet/traincap_ctl.sh          (DRY=1: log the decisions of one cycle, change nothing)
#   every INTERVAL s it
#   (a) refreshes the train-only snapshot of the live nightgen2 manifest (eval.traincap snapshot: no CONFIRM / val row is parsed) and derives the state: accepted train plate scenes, T2 scans, dead markers, QA records, variants;
#   (b) submits render waves (job name tcap_render, nice 200, at most MAX_RENDER_TASKS = 12 tasks alive in total, throttle <= 12) for the accepted scenes without a T2 scan; claims are atomic; a worker waits for new scenes while the
#       generation chain is alive and leaves after IDLE_MAX_S (600) without work;
#   (c) gives the other tracks PRIORITY: while a GPU job of the sealed run or of the validation / real-session / repeat runs (frz_, vfz_, rs_ gpu* kfb* mprice*, vrep_render) is pending for a reason other than its dependency, the
#       render throttle and the ng2_gen throttle drop to THROTTLE_LOW / NG2_THROTTLE_LOW after 2 min, the render workers yield after 25 min (state/YIELD); both are undone after 10 min without such a waiting job;
#   (d) keeps the GPU-hour account of MY jobs (generation tasks ng2_gen since the train start + render tasks tcap_render, from sacct, never below the per-scene seconds): at GPU_H_STOP_GEN the generation is stopped (STOP file: scenes in
#       flight finish), at GPU_H_BUDGET the render arrays are cancelled;
#   (e) runs ONE variants -> QA -> lists chain at a time (the first one as soon as the first T2 scan exists, then whenever >= INTERMEDIATE_MIN_VAR scans lack variants), and ONE final chain (+ E2 causes, table-object report, E2-only list,
#       join check, FINAL_OK) once the generation chain has ended (no ng2_gen / ng2_fin job for 2 cycles), every accepted scene has a T2 scan or a dead marker and no render task is alive;
#   (f) retries a dead scene once when the reason is infrastructure, else leaves it dead and listed.
#   exit: $OUT/ctl/DONE (one line; the first word is COMPLETE or why not; anything but COMPLETE also writes $OUT/FAILED), $OUT/ctl/state.txt (snapshot of the last cycle), $OUT/ctl/ctl.log.  It never touches $S/confirmcap, $S/frozen or any CONFIRM / val scene; $S/nightgen2 is read-only for it
#   (the only writes there: the STOP file at the GPU stop, and ArrayTaskThrottle of the ng2_gen array).
# times: EST (cluster clock) / CST (workstation)
set -uo pipefail
export LC_ALL=C
P=${TC_P:-/nfs/roberts/project/cpsc4900/cpsc4900_njl36}; S=${TC_S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
CODE=${CODE:?}; OUT=${OUT:-$S/traincap}; ND=${ND:-$S/nightgen2}; MANIFEST=${MANIFEST:-$OUT/manifest_train.jsonl}; LIVE=${LIVE_MANIFEST:-$ND/manifest.jsonl}
case "$OUT" in $S/traincap*) ;; *) echo "REFUSED: OUT must be under $S/traincap"; exit 2;; esac
DRY=${DRY:-0}; INTERVAL=${INTERVAL:-180}
THROTTLE_MAX=${THROTTLE_MAX:-12}; THROTTLE_LOW=${THROTTLE_LOW:-3}; NG2_THROTTLE=${NG2_THROTTLE:-6}; NG2_THROTTLE_LOW=${NG2_THROTTLE_LOW:-3}
GPU_H_STOP_GEN=${GPU_H_STOP_GEN:-78}; GPU_H_BUDGET=${GPU_H_BUDGET:-88}; MAX_RENDER_TASKS=${MAX_RENDER_TASKS:-12}; SACCT_FROM=${SACCT_FROM:-2026-12-04T15:00:00}
CTL=$OUT/ctl; [ "$DRY" = 1 ] && CTL=$OUT/ctl_dry
mkdir -p $CTL/retried $OUT/logs $OUT/state $OUT/lists
MYJOB=${SLURM_JOB_ID:-0}
for v in $(compgen -e | grep '^SLURM_'); do unset "$v"; done        # a job submitted from a job must not inherit this job's allocation variables
cst() { TZ=America/Chicago date "$@"; }
T_EXIT=$(( $(date +%s) + 22*3600 + 1800 ))
PRIO_LOWER_S=${PRIO_LOWER_S:-120}; PRIO_YIELD_S=${PRIO_YIELD_S:-1500}; PRIO_CLEAR_S=${PRIO_CLEAR_S:-600}; YIELD_MAX_S=${YIELD_MAX_S:-10800}; INTERMEDIATE_MIN_VAR=${INTERMEDIATE_MIN_VAR:-6}; POST_GAP_S=${POST_GAP_S:-600}; WAVE_GAP_S=${WAVE_GAP_S:-240}; SACCT_GAP_S=${SACCT_GAP_S:-600}; GEN_QUIET_NEEDED=${GEN_QUIET_NEEDED:-2}
INFRA_RE='time limit|timed out|timeout|node.?fail|cuda|optix|out of memory|oom|no space|stale file|input/output|connection|killed|cancel|preempt|gpu|device|nfs|cannot allocate|resource temporarily|transport endpoint|bus error'
log() { printf '%s EST / %s CST  %s\n' "$(date '+%F %T')" "$(cst +%T)" "$*" | tee -a $CTL/ctl.log; }
run() { if [ "$DRY" = 1 ]; then log "DRY would run: $*"; return 0; else "$@"; fi; }

module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline
log "controller start job $MYJOB code $(cat $CODE/COMMIT) dry=$DRY interval=${INTERVAL}s render tasks <= $MAX_RENDER_TASKS throttle low $THROTTLE_LOW; GPU-h: stop generation at $GPU_H_STOP_GEN, cancel renders at $GPU_H_BUDGET; hard exit $(cst -d @$T_EXIT '+%F %T') CST"
rm -f $CTL/DONE; [ "$DRY" = 1 ] || rm -f $OUT/FAILED
if ! sbatch --test-only --account=cpsc4900 --partition=day --wrap=true > $CTL/selftest.out 2>&1; then
  log "SELF-TEST FAILED: sbatch from inside a job does not work: $(tail -n 2 $CTL/selftest.out | tr '\n' ' ')"; echo "CONTROLLER_CANNOT_SUBMIT $(date '+%F %T') EST" > $CTL/DONE; exit 1
fi
log "self-test: sbatch works inside the controller job"

listvar() { find -L $OUT/var/$1/$2 -mindepth 2 -maxdepth 2 -name gt.json 2>/dev/null | awk -F/ '{print $(NF-1)}' | sort; }
sumget() { grep -m1 "^ \"$1\":" $OUT/lists/traincap_summary.json 2>/dev/null | sed -E 's/.*: *([0-9]+).*/\1/'; }
lines() { wc -l < "$1" | tr -d ' '; }
gpu_h_render_s() { awk -F'\t' '{s+=$4} END{printf "%.2f", s/3600}' $OUT/state/render_times.tsv 2>/dev/null || echo 0.00; }
gpu_h_gen_s() { cat $ND/state/gen/s99[45]*.json 2>/dev/null | grep -o '"secs": [0-9]*' | awk '{s+=$2} END{printf "%.2f", s/3600}'; }
GH_SACCT=""; LAST_SACCT=0
gpu_account() {              # GPU hours of MY jobs: sacct elapsed of ng2_gen + tcap_render tasks since the train start (1 GPU each); fallback: per-scene seconds.  Sets GH_GEN, GH_REN, GH.
  local now=$(date +%s) out
  if [ $((now - LAST_SACCT)) -ge $SACCT_GAP_S ] || [ -z "$GH_SACCT" ]; then
    LAST_SACCT=$now
    out=$(timeout 60 sacct -n -P -X --name=ng2_gen,tcap_render -S $SACCT_FROM -o JobName,Elapsed 2>/dev/null) && \
      GH_SACCT=$(echo "$out" | awk -F'|' '{gsub(/ /,"",$2); n=split($2,a,"-"); t=(n==2)?a[2]:a[1]; d=(n==2)?a[1]:0; m=split(t,b,":"); s=(m==3)?b[1]*3600+b[2]*60+b[3]:b[1]*60+b[2]; s+=d*86400; if ($1=="ng2_gen") g+=s; else r+=s} END{printf "%.2f %.2f", g/3600, r/3600}')
  fi
  local sg=$(gpu_h_gen_s) sr=$(gpu_h_render_s)      # the per-scene seconds are a lower bound of what sacct reports (no idle waits, no start-up): the larger of the two counts, so an empty sacct answer cannot hide the spending
  if [ -n "$GH_SACCT" ]; then GH_GEN=$(awk -v a=${GH_SACCT% *} -v b=$sg 'BEGIN{printf "%.2f", (a>b)?a:b}'); GH_REN=$(awk -v a=${GH_SACCT#* } -v b=$sr 'BEGIN{printf "%.2f", (a>b)?a:b}'); else GH_GEN=$sg; GH_REN=$sr; fi
  GH=$(awk -v a=$GH_GEN -v b=$GH_REN 'BEGIN{printf "%.2f", a+b}')
}
gen_alive() { echo "$SQ" | awk -F'|' '$2=="ng2_gen" || $2=="ng2_fin"' | grep -q .; }
refresh() {
  python -m eval.traincap snapshot --src $LIVE --dst $MANIFEST > $CTL/snapshot.last 2>>$CTL/ctl.err || return 1
  python -m eval.traincap rows --manifest $MANIFEST --out $CTL/rows.tsv 2>>$CTL/ctl.err || return 1
  cut -f1 $CTL/rows.tsv | sort > $CTL/acc.txt
  find $OUT/T2/scans -mindepth 2 -maxdepth 2 -name gt.json 2>/dev/null | awk -F/ '{print $(NF-1)}' | sort > $CTL/t2.txt
  ls $OUT/state/dead 2>/dev/null | sed -n 's/^T2_\(.*\)\.json$/\1/p' | sort > $CTL/dead.txt
  find $OUT/state/claims -mindepth 1 -maxdepth 1 -type d -mmin -75 2>/dev/null | sed -n 's|.*/T2_||p' | sort > $CTL/claims_live.txt
  sort -u $CTL/t2.txt $CTL/dead.txt | comm -12 - $CTL/acc.txt > $CTL/resolved.txt
  comm -23 $CTL/acc.txt $CTL/resolved.txt > $CTL/backlog.txt
  comm -23 $CTL/backlog.txt $CTL/claims_live.txt > $CTL/unclaimed.txt
  for v in v3b_nom v3b_high; do for l in stock T2; do listvar $v $l > $CTL/var_${v}_$l.txt; done; done
  sort $CTL/t2.txt | comm -12 - $CTL/var_v3b_nom_stock.txt | comm -12 - $CTL/var_v3b_nom_T2.txt | comm -12 - $CTL/var_v3b_high_stock.txt | comm -12 - $CTL/var_v3b_high_T2.txt > $CTL/var_ok.txt
  comm -23 $CTL/t2.txt $CTL/var_ok.txt > $CTL/var_missing.txt
  ls $OUT/qa 2>/dev/null | sed -n 's/\.json$//p' | sort > $CTL/qa.txt
  comm -23 $CTL/resolved.txt $CTL/qa.txt > $CTL/qa_missing.txt
  return 0
}

retry_dead_infra() {          # (f) retry once when the reason is infrastructure; the decision is recorded either way
  local f b rc reason class
  for f in $OUT/state/dead/T2_*.json; do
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

post_chain_needed() {         # 0 when the lists are not an up-to-date function of everything that exists
  [ -s $CTL/var_missing.txt ] && return 0
  [ -s $CTL/qa_missing.txt ] && return 0
  local sj=$OUT/lists/traincap_summary.json newest
  [ -f $sj ] || return 0
  newest=$(ls -t $OUT/qa/*.json 2>/dev/null | head -1)
  [ -n "$newest" ] && [ "$newest" -nt $sj ] && return 0
  [ "$(sumget n_accepted_plate_confirm)" = "$(lines $CTL/acc.txt)" ] || return 0
  [ "$(sumget n_pending)" = "$(lines $CTL/backlog.txt)" ] || return 0
  return 1
}
LAST_POST=0; STALL=0; N_FINAL=0; N_POSTS=0; LAST_WAVE=0; N_WAVES=0; ATT=""; FINAL_SUBMITTED=0; UNCL_CYCLES=0; GEN_QUIET=0; GEN_STOPPED_BY_BUDGET=0
submit_post() {               # $1 shards, $2 label, $3 final (0/1)
  local o=$CTL/post_$(date +%s).out
  if [ "$DRY" = 1 ]; then log "DRY would submit the post chain (NORENDER=1 NSHARD=$1 FINAL=$3, $2)"; return 0; fi
  CODE=$CODE OUT=$OUT NSHARD=$1 NORENDER=1 FINAL=$3 bash $CODE/scripts/bouchet/traincap_chain.sh > $o 2>&1
  if [ -f $CTL/var_missing_at_submit.txt ] && [ "$(comm -12 $CTL/var_missing_at_submit.txt $CTL/var_missing.txt | wc -l)" -gt 0 ]; then STALL=$((STALL+1)); else STALL=0; fi
  [ $STALL -ge 3 ] && ATT="3 post chains in a row left the same scans without variants: $(comm -12 $CTL/var_missing_at_submit.txt $CTL/var_missing.txt | head -3 | tr '\n' ' ')"
  cp $CTL/var_missing.txt $CTL/var_missing_at_submit.txt
  if grep -q '^lists \|^finalize ' $o; then log "post chain ($2, $1 shards, final=$3): $(tr '\n' ';' < $o | cut -c1-260)"; LAST_POST=$(date +%s); N_POSTS=$((N_POSTS+1)); return 0; fi
  log "post chain submission FAILED ($2): $(tail -n 3 $o | tr '\n' ';' | cut -c1-300)"; ATT="post chain submission failed"; return 1
}
submit_wave() {               # $1 tasks, $2 throttle
  local n=$1 th=$2 J
  if [ "$DRY" = 1 ]; then log "DRY would submit a render array of $n tasks (throttle $th, nice 200)"; return 0; fi
  J=$(CODE=$CODE OUT=$OUT ARMS=T2 MANIFEST=$MANIFEST LIVE_MANIFEST=$LIVE sbatch --parsable --export=ALL --nice=200 --array=0-$((n-1))%$th $CODE/scripts/bouchet/traincap_render.sbatch 2>&1)
  case "$J" in [0-9]*) log "render wave $((N_WAVES+1)): array $J of $n tasks (throttle $th, nice 200)"; N_WAVES=$((N_WAVES+1)); LAST_WAVE=$(date +%s);;
               *) log "render wave submission FAILED: $J"; ATT="render wave submission failed";; esac
}
set_throttle() {              # $1 throttle for every tcap_render array that still has pending tasks, $2 throttle of the ng2_gen array (restored to NG2_THROTTLE)
  local id
  for id in $(echo "$SQ" | awk -F'|' '$2=="tcap_render" && $3=="PENDING" {split($1,a,"_"); print a[1]}' | sort -u); do
    run scontrol update JobId=$id ArrayTaskThrottle=$1 && log "ArrayTaskThrottle of render array $id set to $1"
  done
  for id in $(echo "$SQ" | awk -F'|' '$2=="ng2_gen" && $3=="PENDING" {split($1,a,"_"); print a[1]}' | sort -u); do
    run scontrol update JobId=$id ArrayTaskThrottle=$2 && log "ArrayTaskThrottle of the generation array $id set to $2"
  done
}
finish() {                    # $1 status word
  local line="$1 $(date '+%F %T') EST / $(cst '+%F %T') CST accepted=$(lines $CTL/acc.txt) t2=$(lines $CTL/t2.txt) dead=$(lines $CTL/dead.txt) backlog=$(lines $CTL/backlog.txt) var_missing=$(lines $CTL/var_missing.txt) qa_missing=$(lines $CTL/qa_missing.txt) both_pass=$(sumget n_both_pass) failed=$(sumget n_failed) pending=$(sumget n_pending) gpu_h=$GH (gen $GH_GEN, render $GH_REN)"
  echo "$line" > $CTL/DONE; log "DONE: $line"
  [ "$DRY" = 1 ] || { [ "$1" = COMPLETE ] || echo "$line" > $OUT/FAILED; }          # cluster_wait.sh --fail-marker: anything but COMPLETE
  echo "- $(date '+%F %T') EST ($(cst '+%T') CST) [ctl] $line" >> $OUT/STATUS.md
}

ITER=0; PRIO_SINCE=0; PRIO_CLEAR_SINCE=$(date +%s); LOWERED=0; YIELDING=0; YIELD_AT=0; YIELD_EXPIRED=0; BUDGET_HIT=0; GH=0; GH_GEN=0; GH_REN=0
[ "$DRY" = 1 ] || rm -f $OUT/state/YIELD $OUT/state/STOP
while :; do
  ITER=$((ITER+1)); now=$(date +%s)
  SQ=$(squeue -r -h -u $USER -o '%i|%j|%T|%M|%r' 2>/dev/null) || { log "squeue failed: cycle skipped"; sleep 60; continue; }
  if ! refresh; then N_ERR=$((${N_ERR:-0}+1)); log "state refresh failed ($N_ERR): $(tail -n 1 $CTL/ctl.err 2>/dev/null | cut -c1-200)"; [ $N_ERR -ge 5 ] && ATT="state refresh keeps failing"; sleep 60; continue; fi
  N_ERR=0
  gpu_account
  r_run=$(echo "$SQ" | awk -F'|' '$2=="tcap_render" && $3=="RUNNING"' | wc -l)
  r_pd=$(echo "$SQ" | awk -F'|' '$2=="tcap_render" && $3=="PENDING"' | wc -l)
  post_alive=$(echo "$SQ" | awk -F'|' '$2 ~ /^tcap_(var|qa|lists|e2c|e2r|e2o|join|fin)$/' | wc -l)
  other_wait=$(echo "$SQ" | awk -F'|' '($2 ~ /^(frz|vfz|rs|fm)_(gpu|kfb|mprice)/ || $2=="vrep_render") && $3=="PENDING" && $5 !~ /Dependency|BeginTime|JobHeld|launch_failed|JobArrayTaskLimit/' | wc -l)
  if gen_alive; then GEN_QUIET=0; GEN_ALIVE=1; else GEN_QUIET=$((GEN_QUIET+1)); GEN_ALIVE=0; fi
  acc_n=$(lines $CTL/acc.txt); bl_n=$(lines $CTL/backlog.txt); un_n=$(lines $CTL/unclaimed.txt); var_n=$(lines $CTL/var_missing.txt)
  {
    echo "state $(date '+%F %T') EST / $(cst '+%F %T') CST  controller job $MYJOB iter $ITER"
    echo "scenes: accepted $acc_n  T2 scans $(lines $CTL/t2.txt)  dead $(lines $CTL/dead.txt)  backlog $bl_n (unclaimed $un_n)  var_missing $var_n  qa_missing $(lines $CTL/qa_missing.txt)"
    echo "generation chain alive: $GEN_ALIVE (quiet cycles $GEN_QUIET)   queue: render running $r_run pending $r_pd  post jobs $post_alive  other tracks' GPU jobs waiting $other_wait  lowered $LOWERED yielding $YIELDING  waves $N_WAVES  posts $N_POSTS final posts $N_FINAL"
    echo "GPU-hours of my jobs: $GH (generation $GH_GEN + render $GH_REN) of budget $GPU_H_BUDGET (generation stops at $GPU_H_STOP_GEN)"
    echo "lists: both_pass $(sumget n_both_pass) failed $(sumget n_failed) pending $(sumget n_pending) of accepted $(sumget n_accepted_plate_confirm)"
    [ -n "$ATT" ] && echo "ATTENTION $ATT"
  } > $CTL/state.txt.new; mv $CTL/state.txt.new $CTL/state.txt
  [ $((ITER % 5)) -eq 1 ] && log "cycle: gen alive $GEN_ALIVE acc $acc_n t2 $(lines $CTL/t2.txt) dead $(lines $CTL/dead.txt) backlog $bl_n var_missing $var_n | render R $r_run PD $r_pd | post $post_alive | others waiting $other_wait | GPU-h $GH"
  [ "$(lines $CTL/dead.txt)" -ge 6 ] && ATT="$(lines $CTL/dead.txt) dead scenes"

  if [ $now -ge $T_EXIT ]; then finish "TIMEOUT_EXIT"; break; fi

  # ---- (c) priority of the other tracks (render throttle and generation throttle)
  if [ $other_wait -gt 0 ]; then
    PRIO_CLEAR_SINCE=0; [ $PRIO_SINCE -eq 0 ] && PRIO_SINCE=$now
    age=$((now - PRIO_SINCE))
    if [ $age -ge $PRIO_LOWER_S ] && [ $LOWERED -eq 0 ]; then LOWERED=1; log "a GPU job of another track has waited $((age/60)) min for a GPU (not for its dependency): throttles lowered (render $THROTTLE_LOW, generation $NG2_THROTTLE_LOW)"; set_throttle $THROTTLE_LOW $NG2_THROTTLE_LOW; fi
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
    run touch $OUT/state/STOP; run scancel -u $USER -n tcap_render; sleep 20
  fi

  # ---- (f) dead scenes
  retry_dead_infra

  # ---- orphan claims: no render worker alive -> a claim without a result is dead weight (workers reclaim only claims older than 75 min)
  if [ $((r_run + r_pd)) -eq 0 ] && [ -s $CTL/claims_live.txt ]; then
    orph=$(comm -12 $CTL/backlog.txt $CTL/claims_live.txt)
    for s in $orph; do run rm -rf $OUT/state/claims/T2_$s; done
    [ -n "$orph" ] && log "orphan claims of scenes without a worker released: $(echo $orph | wc -w)" && refresh
  fi

  # ---- (b) render waves: one worker per unclaimed scene beyond the pending ones, at most MAX_RENDER_TASKS alive; while the generation is alive a lone scene waits two cycles (a running worker usually takes it)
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
    if [ $((r_run + r_pd)) -eq 0 ] && [ $GEN_QUIET -ge $GEN_QUIET_NEEDED ]; then
      if [ "$bl_n" -eq 0 ] || [ $BUDGET_HIT -eq 1 ]; then render_over=1; fi
    fi
    if [ $render_over -eq 1 ]; then
      if [ $FINAL_SUBMITTED -eq 1 ] && [ -f $OUT/lists/FINAL_OK ] && ! post_chain_needed; then finish "COMPLETE"; break; fi
      if [ $FINAL_SUBMITTED -eq 1 ] && [ -f $OUT/lists/FINAL_FAILED.json ] && ! post_chain_needed && [ $N_FINAL -ge 3 ]; then finish "FINAL_CHECKS_FAILED"; break; fi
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
