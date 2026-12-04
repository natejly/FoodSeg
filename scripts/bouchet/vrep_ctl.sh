#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --job-name=vrep_ctl
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=12:00:00
#SBATCH --requeue
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/valrep/logs/%x-%j.out
# VAL repeat captures: the unattended CONTROLLER (docs/VAL_REPEAT.md; model: valcap_ctl.sh).  A CPU job; every decision is derived from the queue and from files, so it can be requeued / restarted at any time.
#   submit:   export CODE=$S/valrep/code_<sha8>; sbatch --export=ALL $CODE/scripts/bouchet/vrep_ctl.sh          (DRY=1: log the decisions of one cycle, change nothing)
#   every INTERVAL s it
#   (a) submits render arrays (job name vrep_render, nice 200, throttle THROTTLE_MAX <= 12; never more than MAX_RENDER_TASKS = 12 tasks alive in all arrays together, so at most 12 GPUs at a time) so that the capacity covers the (scene, repeat) pairs without a scan (claims are atomic; a worker with nothing to claim exits);
#   (b) gives the other tracks PRIORITY: while a GPU job of the sealed run or of the validation / real-session runs (frz_, vfz_, rs_ gpu* / kfb* / mprice*) is pending for a reason other than its dependency, the render arrays'
#       throttle is lowered to THROTTLE_LOW after 2 min, and after 25 min the workers are asked to yield (state/YIELD: finish the current scene, leave the slot); both are undone after 10 min without such a waiting job;
#   (c) keeps a GPU-hour account (state/render_times.tsv) and cancels the render arrays above GPU_H_BUDGET;
#   (d) once nothing is left to render, runs ONE post chain (synth.qa_gate -> QA -> lists -> consistency checks, FINAL_OK) and ends with $OUT/ctl/DONE;
#   (e) retries a dead pair once when the reason is infrastructure, else leaves it dead and listed.
#   exit: $OUT/ctl/DONE (one line), $OUT/ctl/state.txt (snapshot of the last cycle), $OUT/ctl/ctl.log.  It never touches $S/confirmcap, $S/frozen or any CONFIRM scene; $S/nightgen2 and $S/valcap are read-only.
# times: EST (cluster clock) / CST (workstation)
set -uo pipefail
export LC_ALL=C
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; OUT=${OUT:-$S/valrep}; MANIFEST=${MANIFEST:-$S/valcap/manifest_val.jsonl}; IDS=${IDS:-$S/valcap/lists/val_plates_both.txt}
case "$OUT" in $S/valrep*) ;; *) echo "REFUSED: OUT must be under $S/valrep"; exit 2;; esac
DRY=${DRY:-0}; INTERVAL=${INTERVAL:-180}
THROTTLE_MAX=${THROTTLE_MAX:-12}; THROTTLE_LOW=${THROTTLE_LOW:-3}; GPU_H_BUDGET=${GPU_H_BUDGET:-45}; MAX_RENDER_TASKS=${MAX_RENDER_TASKS:-12}
CTL=$OUT/ctl; [ "$DRY" = 1 ] && CTL=$OUT/ctl_dry
mkdir -p $CTL/retried $OUT/logs $OUT/state $OUT/lists
MYJOB=${SLURM_JOB_ID:-0}
for v in $(compgen -e | grep '^SLURM_'); do unset "$v"; done        # a job submitted from a job must not inherit this job's allocation variables
cst() { TZ=America/Chicago date "$@"; }
T_EXIT=$(( $(date +%s) + 11*3600 + 1800 ))
PER_TASK=12; MIN_PER_SCENE=14; POST_GAP_S=600; WAVE_GAP_S=300
INFRA_RE='time limit|timed out|timeout|node.?fail|cuda|optix|out of memory|oom|no space|stale file|input/output|connection|killed|cancel|preempt|gpu|device|nfs|cannot allocate|resource temporarily|transport endpoint|bus error'
log() { printf '%s EST / %s CST  %s\n' "$(date '+%F %T')" "$(cst +%T)" "$*" | tee -a $CTL/ctl.log; }
run() { if [ "$DRY" = 1 ]; then log "DRY would run: $*"; return 0; else "$@"; fi; }

module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline
log "controller start job $MYJOB code $(cat $CODE/COMMIT) dry=$DRY interval=${INTERVAL}s throttle max $THROTTLE_MAX low $THROTTLE_LOW budget ${GPU_H_BUDGET} GPU-h hard exit $(cst -d @$T_EXIT '+%F %T') CST"
rm -f $CTL/DONE
if ! sbatch --test-only --account=cpsc4900 --partition=day --wrap=true > $CTL/selftest.out 2>&1; then
  log "SELF-TEST FAILED: sbatch from inside a job does not work: $(tail -n 2 $CTL/selftest.out | tr '\n' ' ')"; echo "CONTROLLER_CANNOT_SUBMIT $(date '+%F %T') EST" > $CTL/DONE; exit 1
fi
log "self-test: sbatch works inside the controller job"

sumget() { grep -m1 "^ \"$1\":" $OUT/lists/valrep_summary.json 2>/dev/null | sed -E 's/.*: *([0-9]+).*/\1/'; }
lines() { wc -l < "$1" | tr -d ' '; }
gpu_h() { awk -F'\t' '{s+=$4} END{printf "%.2f", s/3600}' $OUT/state/render_times.tsv 2>/dev/null || echo 0.00; }
refresh() {                    # tokens are "<arm>_<scene>", e.g. rep2_s992200
  python -m eval.valrep rows --manifest $MANIFEST --ids $IDS --out $CTL/rows.tsv 2>>$CTL/ctl.err || return 1
  cut -f1 $CTL/rows.tsv | sort > $CTL/acc.txt
  [ -s $CTL/acc.txt ] || return 1
  for r in rep2 rep3; do sed "s/^/${r}_/" $CTL/acc.txt; done | sort > $CTL/pairs.txt
  find $OUT/rep2/scans $OUT/rep3/scans -mindepth 2 -maxdepth 2 -name gt.json 2>/dev/null | awk -F/ '{print $(NF-3)"_"$(NF-1)}' | sort > $CTL/scans.txt
  ls $OUT/state/dead 2>/dev/null | sed -n 's/^\(rep[23]_s[0-9]*\)\.json$/\1/p' | sort > $CTL/dead.txt
  find $OUT/state/claims -mindepth 1 -maxdepth 1 -type d -mmin -75 -printf '%f\n' 2>/dev/null | sort > $CTL/claims_live.txt
  sort -u $CTL/scans.txt $CTL/dead.txt | comm -12 - $CTL/pairs.txt > $CTL/resolved.txt
  comm -23 $CTL/pairs.txt $CTL/resolved.txt > $CTL/backlog.txt
  comm -23 $CTL/backlog.txt $CTL/claims_live.txt > $CTL/unclaimed.txt
  for r in rep2 rep3; do ls $OUT/qa/$r 2>/dev/null | sed -n "s/^\(s[0-9]*\)\.json\$/${r}_\1/p"; done | sort > $CTL/qa.txt
  comm -23 $CTL/resolved.txt $CTL/qa.txt > $CTL/qa_missing.txt
  return 0
}

retry_dead_infra() {          # (e) retry once when the reason is infrastructure; the decision is recorded either way
  local f b rc reason class
  for f in $OUT/state/dead/rep[23]_*.json; do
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
  [ -s $CTL/qa_missing.txt ] && return 0
  local sj=$OUT/lists/valrep_summary.json newest
  [ -f $sj ] || return 0
  newest=$(ls -t $OUT/qa/rep2/*.json $OUT/qa/rep3/*.json 2>/dev/null | head -1)
  [ -n "$newest" ] && [ "$newest" -nt $sj ] && return 0
  [ "$(sumget n_scenes)" = "$(lines $CTL/acc.txt)" ] || return 0
  return 1
}
LAST_POST=0; N_FINAL=0; LAST_WAVE=0; N_WAVES=0; ATT=""; FINAL_SUBMITTED=0
submit_post() {               # $1 label
  local o=$CTL/post_$(date +%s).out
  if [ "$DRY" = 1 ]; then log "DRY would submit the post chain (NORENDER=1, $1)"; return 0; fi
  CODE=$CODE NSHARD=8 NORENDER=1 OUT=$OUT bash $CODE/scripts/bouchet/vrep_chain.sh > $o 2>&1
  if grep -q '^finalize ' $o; then log "post chain ($1): $(tr '\n' ';' < $o | cut -c1-260)"; LAST_POST=$(date +%s); return 0; fi
  log "post chain submission FAILED ($1): $(tail -n 3 $o | tr '\n' ';' | cut -c1-300)"; ATT="post chain submission failed"; return 1
}
submit_wave() {               # $1 tasks, $2 throttle
  local n=$1 th=$2 J
  if [ "$DRY" = 1 ]; then log "DRY would submit a render array of $n tasks (throttle $th, nice 200)"; return 0; fi
  J=$(CODE=$CODE OUT=$OUT MANIFEST=$MANIFEST IDS=$IDS sbatch --parsable --export=ALL --nice=200 --array=0-$((n-1))%$th $CODE/scripts/bouchet/vrep_render.sbatch 2>&1)
  case "$J" in [0-9]*) log "render wave $((N_WAVES+1)): array $J of $n tasks (throttle $th, nice 200)"; N_WAVES=$((N_WAVES+1)); LAST_WAVE=$(date +%s);;
               *) log "render wave submission FAILED: $J"; ATT="render wave submission failed";; esac
}
set_throttle() {              # $1 throttle for every vrep_render array that still has pending tasks
  local id
  for id in $(echo "$SQ" | awk -F'|' '$2=="vrep_render" && $3=="PENDING" {split($1,a,"_"); print a[1]}' | sort -u); do
    run scontrol update JobId=$id ArrayTaskThrottle=$1 && log "ArrayTaskThrottle of render array $id set to $1"
  done
}
finish() {                    # $1 status word
  local line="$1 $(date '+%F %T') EST / $(cst '+%F %T') CST pairs=$(lines $CTL/pairs.txt) scans=$(lines $CTL/scans.txt) dead=$(lines $CTL/dead.txt) backlog=$(lines $CTL/backlog.txt) qa_missing=$(lines $CTL/qa_missing.txt) n_3valid=$(sumget n_3valid) n_ge2valid=$(sumget n_ge2valid) failed_repeats=$(sumget n_failed_repeats) gpu_h=$(gpu_h)"
  echo "$line" > $CTL/DONE; log "DONE: $line"
  echo "- $(date '+%F %T') EST ($(cst '+%T') CST) [ctl] $line" >> $OUT/STATUS.md
}

ITER=0; FRZ_SINCE=0; FRZ_CLEAR_SINCE=$(date +%s); LOWERED=0; YIELDING=0; BUDGET_HIT=0
[ "$DRY" = 1 ] || rm -f $OUT/state/YIELD
while :; do
  ITER=$((ITER+1)); now=$(date +%s)
  SQ=$(squeue -r -h -u $USER -o '%i|%j|%T|%M|%r' 2>/dev/null) || { log "squeue failed: cycle skipped"; sleep 60; continue; }
  if ! refresh; then N_ERR=$((${N_ERR:-0}+1)); log "state refresh failed ($N_ERR)"; [ $N_ERR -ge 5 ] && ATT="state refresh keeps failing"; sleep 60; continue; fi
  N_ERR=0
  r_run=$(echo "$SQ" | awk -F'|' '$2=="vrep_render" && $3=="RUNNING"' | wc -l)
  r_pd=$(echo "$SQ" | awk -F'|' '$2=="vrep_render" && $3=="PENDING"' | wc -l)
  post_alive=$(echo "$SQ" | awk -F'|' '$2 ~ /^vrep_(gate|qa|lists|e2c|fin)$/' | wc -l)
  other_wait=$(echo "$SQ" | awk -F'|' '$2 ~ /^(frz|vfz|rs|fm)_(gpu|kfb|mprice)/ && $3=="PENDING" && $5 !~ /Dependency|BeginTime|JobHeld|launch_failed/' | wc -l)
  bl_n=$(lines $CTL/backlog.txt); un_n=$(lines $CTL/unclaimed.txt); GH=$(gpu_h)
  cap_run=$(echo "$SQ" | awk -F'|' '$2=="vrep_render" && $3=="RUNNING" {n=split($4,a,":"); if (n==3) m=a[1]*60+a[2]; else m=a[1]; r=178-m-25; if (r<0) r=0; c+=r/'$MIN_PER_SCENE'+0.5} END{printf "%d", c}')
  cap=$((cap_run + r_pd*PER_TASK))
  {
    echo "state $(date '+%F %T') EST / $(cst '+%F %T') CST  controller job $MYJOB iter $ITER"
    echo "pairs: wanted $(lines $CTL/pairs.txt)  scans $(lines $CTL/scans.txt)  dead $(lines $CTL/dead.txt)  backlog $bl_n (unclaimed $un_n)  qa_missing $(lines $CTL/qa_missing.txt)"
    echo "queue: render running $r_run pending $r_pd (capacity ~$cap pairs)  post jobs $post_alive  other tracks' GPU jobs waiting $other_wait  lowered $LOWERED yielding $YIELDING  waves $N_WAVES  final posts $N_FINAL"
    echo "GPU-hours of finished renders: $GH of budget $GPU_H_BUDGET"
    echo "lists: n_3valid $(sumget n_3valid) n_ge2valid $(sumget n_ge2valid) failed_repeats $(sumget n_failed_repeats) of scenes $(sumget n_scenes)"
    [ -n "$ATT" ] && echo "ATTENTION $ATT"
  } > $CTL/state.txt.new; mv $CTL/state.txt.new $CTL/state.txt
  [ $((ITER % 5)) -eq 1 ] && log "cycle: pairs $(lines $CTL/pairs.txt) scans $(lines $CTL/scans.txt) dead $(lines $CTL/dead.txt) backlog $bl_n | render R $r_run PD $r_pd cap ~$cap | post $post_alive | others waiting $other_wait | GPU-h $GH"
  [ "$(lines $CTL/dead.txt)" -ge 6 ] && ATT="$(lines $CTL/dead.txt) dead pairs"

  if [ $now -ge $T_EXIT ]; then finish "TIMEOUT_EXIT"; break; fi

  # ---- (b) priority of the other tracks
  if [ $other_wait -gt 0 ]; then
    FRZ_CLEAR_SINCE=0; [ $FRZ_SINCE -eq 0 ] && FRZ_SINCE=$now
    age=$((now - FRZ_SINCE))
    if [ $age -ge 120 ] && [ $LOWERED -eq 0 ]; then LOWERED=1; log "a GPU job of another track has waited $((age/60)) min for a GPU (not for its dependency): render throttle lowered to $THROTTLE_LOW"; set_throttle $THROTTLE_LOW; fi
    if [ $age -ge 1500 ] && [ $YIELDING -eq 0 ]; then YIELDING=1; log "another track's GPU job waiting $((age/60)) min: render workers asked to yield (state/YIELD)"; run touch $OUT/state/YIELD; fi
  else
    FRZ_SINCE=0; [ $FRZ_CLEAR_SINCE -eq 0 ] && FRZ_CLEAR_SINCE=$now
    if { [ $LOWERED -eq 1 ] || [ $YIELDING -eq 1 ]; } && [ $((now - FRZ_CLEAR_SINCE)) -ge 600 ]; then
      log "no other track's GPU job waiting for 10 min: yield removed, throttle back to $THROTTLE_MAX"
      run rm -f $OUT/state/YIELD; [ $LOWERED -eq 1 ] && set_throttle $THROTTLE_MAX; LOWERED=0; YIELDING=0
    fi
  fi

  # ---- (c) GPU budget
  if [ "$(awk -v g=$GH -v b=$GPU_H_BUDGET 'BEGIN{print (g>=b)?1:0}')" = 1 ] && [ $BUDGET_HIT -eq 0 ]; then
    BUDGET_HIT=1; ATT="GPU budget reached ($GH of $GPU_H_BUDGET GPU-h): render arrays cancelled, backlog $bl_n pair(s) stay unrendered"; log "$ATT"
    run scancel -u $USER -n vrep_render; sleep 20
  fi

  # ---- (e) dead pairs
  retry_dead_infra

  # ---- orphan claims: no render worker alive -> a claim without a result is dead weight (workers reclaim only claims older than 75 min)
  if [ $((r_run + r_pd)) -eq 0 ] && [ -s $CTL/claims_live.txt ]; then
    orph=$(comm -12 $CTL/backlog.txt $CTL/claims_live.txt)
    for s in $orph; do run rm -rf $OUT/state/claims/$s; done
    [ -n "$orph" ] && log "orphan claims of pairs without a worker released: $(echo $orph | wc -w)" && refresh
  fi

  # ---- (a) render arrays
  if [ $BUDGET_HIT -eq 0 ] && [ "$un_n" -gt 0 ] && [ $((now - LAST_WAVE)) -ge $WAVE_GAP_S ] && [ $N_WAVES -lt 10 ] && [ $YIELDING -eq 0 ]; then
    need=$(awk -v u=$un_n -v c=$cap 'BEGIN{n=u*1.1-c; if (n<0) n=0; printf "%d", n}')
    if [ "$need" -gt 0 ]; then
      k=$(( (need + PER_TASK - 1) / PER_TASK )); [ $k -gt $THROTTLE_MAX ] && k=$THROTTLE_MAX
      alive=$((r_run + r_pd)); [ $((alive + k)) -gt $MAX_RENDER_TASKS ] && k=$((MAX_RENDER_TASKS - alive))
      th=$THROTTLE_MAX; [ $LOWERED -eq 1 ] && th=$THROTTLE_LOW; [ $th -gt $k ] && th=$k
      [ $k -ge 1 ] && submit_wave $k $th
    fi
  fi

  # ---- (d) the post chain (ONE at a time), once nothing is left to render
  if [ $post_alive -eq 0 ] && [ $((now - LAST_POST)) -ge $POST_GAP_S ]; then
    render_over=0
    if [ $((r_run + r_pd)) -eq 0 ]; then
      if [ "$bl_n" -eq 0 ] || [ $BUDGET_HIT -eq 1 ] || { [ $N_WAVES -ge 10 ] && [ $YIELDING -eq 0 ]; }; then render_over=1; fi
    fi
    if [ $render_over -eq 1 ]; then
      if [ $FINAL_SUBMITTED -eq 1 ] && [ -f $OUT/lists/FINAL_OK ] && ! post_chain_needed; then finish "COMPLETE"; break; fi
      if [ $FINAL_SUBMITTED -eq 1 ] && [ -f $OUT/lists/FINAL_FAILED.json ] && ! post_chain_needed && [ $N_FINAL -ge 3 ]; then finish "FINAL_CHECKS_FAILED"; break; fi
      if [ $N_FINAL -ge 4 ]; then finish "INCOMPLETE_AFTER_4_FINAL_CHAINS"; break; fi
      N_FINAL=$((N_FINAL+1)); FINAL_SUBMITTED=1; submit_post "final #$N_FINAL"; sleep 30
    fi
  fi
  [ "$DRY" = 1 ] && { log "DRY: one cycle done"; break; }
  sleep $INTERVAL
done
log "controller exit"
exit 0
