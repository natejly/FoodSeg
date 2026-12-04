#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --job-name=ccap_ctl
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=10:00:00
#SBATCH --requeue
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/confirmcap/logs/%x-%j.out
# CONFIRM capture: the unattended CONTROLLER of the production chain (docs/CONFIRM_CAPTURE.md section 7).  A CPU job (no GPU, no image of any scene is opened); every decision is
# derived from the queue and from files, so it can be requeued / restarted at any time.  GENERATION AND AUTOMATIC QA ONLY.
#   submit:   sbatch --export=ALL scripts/bouchet/confirmcap_ctl.sh          (DRY=1: log the decisions of one cycle, change nothing)
#   what it does, every INTERVAL s:
#   (a) generation stopped (no ng2_gen job left, or "confirm" in nightgen2/sets_done for 20 min, or 04:00 CST at the latest): raise ArrayTaskThrottle of every ccap_render array to 12 and, when the
#       render capacity of the queued / running tasks is below the number of accepted scenes without a T2 scan, submit more render arrays (claims are atomic: a worker with nothing to claim exits);
#       held while a frz_ job of the parallel track waits for a reason other than its dependency
#   (b) T2 variants / QA / lists (the NORENDER chain of confirmcap_chain.sh): ONE post chain at a time (the stages are not safe to overlap), whenever >= 8 T2 scans lack a variant (intermediate),
#       and as the final chain once rendering has ended
#   (c) a dead scene (render failed twice) is retried ONCE when the reason is infrastructure (time limit, node / GPU / filesystem error), else left dead and listed
#   (d) 06:45 CST: scancel the render arrays (whatever is complete is listed, the rest is "not rendered in time"); no chain is submitted after 07:15 CST; exit by 07:30 CST
#   exit: $OUT/ctl/DONE (one line), $OUT/ctl/state.txt (snapshot of the last cycle), $OUT/ctl/ctl.log
# times are written as EST (cluster clock) / CST (the workstation and the deadlines)
set -uo pipefail
export LC_ALL=C
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:-$S/confirmcap/code_91f3014e}; OUT=${OUT:-$S/confirmcap}; MANIFEST=${MANIFEST:-$S/nightgen2/manifest.jsonl}
DRY=${DRY:-0}; INTERVAL=${INTERVAL:-180}; CANCEL_OLD=${CANCEL_OLD:-}
CTL=$OUT/ctl; [ "$DRY" = 1 ] && CTL=$OUT/ctl_dry        # a dry run never touches the markers of the real one
mkdir -p $CTL/retried $CTL/raised $OUT/logs
MYJOB=${SLURM_JOB_ID:-0}
for v in $(compgen -e | grep '^SLURM_'); do unset "$v"; done        # a job submitted from a job must not inherit this job's allocation variables
cst() { TZ=America/Chicago date "$@"; }
T_GEN_FORCE=$(cst -d "2026-12-04 04:00" +%s); T_RENDER_STOP=$(cst -d "2026-12-04 06:45" +%s); T_CHAIN_END=$(cst -d "2026-12-04 07:15" +%s); T_EXIT=$(cst -d "2026-12-04 07:30" +%s)
MAX_RENDER_TASKS=28; WAVE_MAX=12; PER_TASK=10; MIN_PER_SCENE=14; INTERMEDIATE_MIN_VAR=${INTERMEDIATE_MIN_VAR:-8}; POST_GAP_S=600; WAVE_GAP_S=360; FRZ_HOLD_S=1200
INFRA_RE='time limit|timed out|timeout|node.?fail|cuda|optix|out of memory|oom|no space|stale file|input/output|connection|killed|cancel|preempt|gpu|device|nfs|cannot allocate|resource temporarily|transport endpoint|bus error'
log() { printf '%s EST / %s CST  %s\n' "$(date '+%F %T')" "$(cst +%T)" "$*" | tee -a $CTL/ctl.log; }
run() { if [ "$DRY" = 1 ]; then log "DRY would run: $*"; return 0; else "$@"; fi; }

module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline
log "controller start job $MYJOB code $(cat $CODE/COMMIT) dry=$DRY interval=${INTERVAL}s; deadlines: render stop $(cst -d @$T_RENDER_STOP '+%F %T') CST, last chain $(cst -d @$T_CHAIN_END +%T) CST, exit $(cst -d @$T_EXIT +%T) CST"
rm -f $CTL/DONE
# self-test: a job must be able to submit jobs (nothing is submitted: --test-only)
if ! sbatch --test-only --account=cpsc4900 --partition=day --wrap=true > $CTL/selftest.out 2>&1; then
  log "SELF-TEST FAILED: sbatch from inside a job does not work: $(tail -n 2 $CTL/selftest.out | tr '\n' ' ')"; echo "CONTROLLER_CANNOT_SUBMIT $(date '+%F %T') EST" > $CTL/DONE; exit 1
fi
log "self-test: sbatch works inside the controller job"
for j in $CANCEL_OLD; do run scancel $j; log "cancelled job $j of the first chain (its CPU stages are owned by this controller)"; done
[ -n "$CANCEL_OLD" ] && sleep 5

listvar() { find -L $OUT/var/$1/$2 -mindepth 2 -maxdepth 2 -name gt.json 2>/dev/null | awk -F/ '{print $(NF-1)}' | sort; }
sumget() { grep -m1 "^ \"$1\":" $OUT/lists/confirmcap_summary.json 2>/dev/null | sed -E 's/.*: *([0-9]+).*/\1/'; }
refresh() {
  python -m eval.confirmcap rows --manifest $MANIFEST --out $CTL/rows.tsv 2>>$CTL/ctl.err || return 1
  cut -f1 $CTL/rows.tsv | sort > $CTL/acc.txt
  [ -s $CTL/acc.txt ] || return 1
  find $OUT/T2/scans -mindepth 2 -maxdepth 2 -name gt.json 2>/dev/null | awk -F/ '{print $(NF-1)}' | sort > $CTL/t2.txt
  ls $OUT/state/dead 2>/dev/null | sed -n 's/^T2_\(.*\)\.json$/\1/p' | sort > $CTL/dead.txt
  find $OUT/state/claims -mindepth 1 -maxdepth 1 -type d -mmin -75 2>/dev/null | sed -n 's|.*/T2_||p' | sort > $CTL/claims_live.txt
  sort -u $CTL/t2.txt $CTL/dead.txt > $CTL/resolved.txt
  comm -23 $CTL/acc.txt $CTL/resolved.txt > $CTL/backlog.txt
  comm -23 $CTL/backlog.txt $CTL/claims_live.txt > $CTL/unclaimed.txt
  for v in v3b_nom v3b_high; do for l in stock T2; do listvar $v $l > $CTL/var_${v}_$l.txt; done; done
  sort $CTL/t2.txt | comm -12 - $CTL/var_v3b_nom_stock.txt | comm -12 - $CTL/var_v3b_nom_T2.txt | comm -12 - $CTL/var_v3b_high_stock.txt | comm -12 - $CTL/var_v3b_high_T2.txt > $CTL/var_ok.txt
  comm -23 $CTL/t2.txt $CTL/var_ok.txt > $CTL/var_missing.txt
  ls $OUT/qa 2>/dev/null | sed -n 's/\.json$//p' | sort > $CTL/qa.txt
  comm -23 $CTL/resolved.txt $CTL/qa.txt > $CTL/qa_missing.txt
  return 0
}
lines() { wc -l < "$1" | tr -d ' '; }

retry_dead_infra() {          # (c) retry once when the reason is infrastructure; the decision is recorded either way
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
  local sj=$OUT/lists/confirmcap_summary.json newest
  [ -f $sj ] || return 0
  newest=$(ls -t $OUT/qa/*.json 2>/dev/null | head -1)
  [ -n "$newest" ] && [ "$newest" -nt $sj ] && return 0
  [ "$(sumget n_accepted_plate_confirm)" = "$(lines $CTL/acc.txt)" ] || return 0
  [ "$(sumget n_pending)" = "$(lines $CTL/backlog.txt)" ] || return 0
  return 1
}
LAST_POST=0; STALL=0; N_FINAL=0; LAST_WAVE=0; N_WAVES=0; STOPPED=0; N_ERR=0; ATT=""
submit_post() {               # $1 shards, $2 label
  local o=$CTL/post_$(date +%s).out
  if [ "$DRY" = 1 ]; then log "DRY would submit the post chain (NORENDER=1 NSHARD=$1, $2)"; return 0; fi
  CODE=$CODE NSHARD=$1 NORENDER=1 bash $CODE/scripts/bouchet/confirmcap_chain.sh > $o 2>&1
  # a scan that was without variants at the previous submission and still is: the chain is not clearing it
  if [ -f $CTL/var_missing_at_submit.txt ] && [ "$(comm -12 $CTL/var_missing_at_submit.txt $CTL/var_missing.txt | wc -l)" -gt 0 ]; then STALL=$((STALL+1)); else STALL=0; fi
  [ $STALL -ge 3 ] && ATT="3 post chains in a row left the same scans without variants: $(comm -12 $CTL/var_missing_at_submit.txt $CTL/var_missing.txt | head -3 | tr '\n' ' ')"
  cp $CTL/var_missing.txt $CTL/var_missing_at_submit.txt
  if grep -q '^lists ' $o; then log "post chain ($2, $1 shards): $(tr '\n' ';' < $o | cut -c1-200)"; LAST_POST=$(date +%s); return 0; fi
  log "post chain submission FAILED ($2): $(tail -n 3 $o | tr '\n' ';' | cut -c1-300)"; ATT="post chain submission failed"; return 1
}
submit_wave() {               # $1 tasks
  local n=$1 J
  if [ "$DRY" = 1 ]; then log "DRY would submit a render array of $n tasks (throttle $n)"; return 0; fi
  J=$(CODE=$CODE OUT=$OUT SRC=manifest ARM=T2 ARMS=T2 sbatch --parsable --export=ALL --array=0-$((n-1))%$n $CODE/scripts/bouchet/confirmcap_render.sbatch 2>&1)
  case "$J" in [0-9]*) log "render wave $((N_WAVES+1)): array $J of $n tasks (throttle $n)"; touch $CTL/raised/${J%%_*}; N_WAVES=$((N_WAVES+1)); LAST_WAVE=$(date +%s);;
               *) log "render wave submission FAILED: $J"; ATT="render wave submission failed";; esac
}
finish() {                    # $1 status word
  local line="$1 $(date '+%F %T') EST / $(cst '+%F %T') CST accepted=$(lines $CTL/acc.txt) t2=$(lines $CTL/t2.txt) dead=$(lines $CTL/dead.txt) backlog=$(lines $CTL/backlog.txt) var_missing=$(lines $CTL/var_missing.txt) qa_missing=$(lines $CTL/qa_missing.txt) both_pass=$(sumget n_both_pass) failed=$(sumget n_failed) pending=$(sumget n_pending)"
  echo "$line" > $CTL/DONE; log "DONE: $line"
  echo "- $(date '+%F %T') EST ($(cst '+%T') CST) [ctl] $line" >> $OUT/STATUS.md
}

ITER=0
while :; do
  ITER=$((ITER+1)); now=$(date +%s)
  SQ=$(squeue -r -h -u $USER -o '%i|%j|%T|%M|%r' 2>/dev/null) || { log "squeue failed: cycle skipped"; sleep 60; continue; }
  if ! refresh; then N_ERR=$((N_ERR+1)); log "state refresh failed ($N_ERR)"; [ $N_ERR -ge 5 ] && ATT="state refresh keeps failing"; sleep 60; continue; fi
  N_ERR=0
  ng2_alive=$(echo "$SQ" | awk -F'|' '$2=="ng2_gen"' | wc -l)
  r_run=$(echo "$SQ" | awk -F'|' '$2=="ccap_render" && $3=="RUNNING"' | wc -l)
  r_pd=$(echo "$SQ" | awk -F'|' '$2=="ccap_render" && $3=="PENDING"' | wc -l)
  post_alive=$(echo "$SQ" | awk -F'|' '$2 ~ /^ccap_(var|qa|lists)$/' | wc -l)
  frz_wait=$(echo "$SQ" | awk -F'|' '$2 ~ /^frz_/ && $3=="PENDING" && $5 !~ /Dependency|BeginTime/' | wc -l)
  sd=$S/nightgen2/sets_done; gen_conf=0
  if [ -f $sd ] && grep -qx confirm $sd && [ -n "$(find $sd -mmin +20 2>/dev/null)" ]; then gen_conf=1; fi
  gen_done=0; { [ "$ng2_alive" -eq 0 ] || [ $gen_conf -eq 1 ] || [ "${FORCE_GEN_DONE:-0}" = 1 ]; } && gen_done=1
  # a frz_ job of MAIN/frozen that waits for a GPU (any reason but its dependency) holds back the throttle raise and new waves for at most FRZ_HOLD_S
  frz_hold=0
  if [ $frz_wait -gt 0 ]; then
    [ -f $CTL/frz_wait_since ] || echo $now > $CTL/frz_wait_since
    [ $((now - $(cat $CTL/frz_wait_since))) -lt $FRZ_HOLD_S ] && frz_hold=1
  else rm -f $CTL/frz_wait_since; fi
  gen_waves=$gen_done; [ $now -ge $T_GEN_FORCE ] && gen_waves=1
  acc_n=$(lines $CTL/acc.txt); bl_n=$(lines $CTL/backlog.txt); un_n=$(lines $CTL/unclaimed.txt); var_n=$(lines $CTL/var_missing.txt)
  cap_run=$(echo "$SQ" | awk -F'|' '$2=="ccap_render" && $3=="RUNNING" {n=split($4,a,":"); if (n==3) m=a[1]*60+a[2]; else m=a[1]; r=178-m-25; if (r<0) r=0; c+=r/'$MIN_PER_SCENE'+0.5} END{printf "%d", c}')
  cap=$((cap_run + r_pd*PER_TASK))
  {
    echo "state $(date '+%F %T') EST / $(cst '+%F %T') CST  controller job $MYJOB iter $ITER"
    echo "generation: ng2_gen jobs $ng2_alive, sets_done confirm (20 min old) $gen_conf -> gen_done $gen_done (waves allowed $gen_waves)"
    echo "scenes: accepted $acc_n  T2 scans $(lines $CTL/t2.txt)  dead $(lines $CTL/dead.txt)  backlog $bl_n (unclaimed $un_n)  var_missing $var_n  qa_missing $(lines $CTL/qa_missing.txt)"
    echo "queue: render running $r_run pending $r_pd (capacity ~$cap scenes)  post jobs $post_alive  frz waiting $frz_wait (hold $frz_hold)  waves $N_WAVES  final posts $N_FINAL"
    echo "lists: both_pass $(sumget n_both_pass) failed $(sumget n_failed) pending $(sumget n_pending) of accepted $(sumget n_accepted_plate_confirm)"
    [ -n "$ATT" ] && echo "ATTENTION $ATT"
  } > $CTL/state.txt.new; mv $CTL/state.txt.new $CTL/state.txt
  [ $((ITER % 5)) -eq 1 ] && log "cycle: acc $acc_n t2 $(lines $CTL/t2.txt) dead $(lines $CTL/dead.txt) backlog $bl_n var_missing $var_n | render R $r_run PD $r_pd cap ~$cap | post $post_alive | gen_done $gen_done"
  [ "$(lines $CTL/dead.txt)" -ge 4 ] && ATT="$(lines $CTL/dead.txt) dead scenes"
  [ "$(sumget n_failed)" != "" ] && [ "$(sumget n_failed)" -ge 6 ] 2>/dev/null && ATT="$(sumget n_failed) scenes failed QA"

  # ---- deadline handling
  if [ $now -ge $T_EXIT ]; then finish "DEADLINE_EXIT"; break; fi
  if [ $now -ge $T_RENDER_STOP ] && [ $STOPPED -eq 0 ]; then
    STOPPED=1; log "render stop time reached: cancelling the render arrays ($r_run running, $r_pd pending); backlog $bl_n scene(s) stay unrendered ('not rendered in time')"
    run scancel -u $USER -n ccap_render; sleep 20
  fi
  if [ $STOPPED -eq 1 ] || [ $now -ge $T_RENDER_STOP ]; then
    if [ $post_alive -eq 0 ] && [ $now -lt $T_CHAIN_END ]; then
      if post_chain_needed; then N_FINAL=$((N_FINAL+1)); submit_post 16 "final after render stop"; sleep 30
      else finish "COMPLETE_AT_DEADLINE"; break; fi
    elif [ $post_alive -eq 0 ]; then
      if post_chain_needed; then finish "DEADLINE_LISTS_STALE"; else finish "COMPLETE_AT_DEADLINE"; fi; break
    fi
    sleep $INTERVAL; continue
  fi

  # ---- (c) dead scenes
  [ $now -lt $((T_RENDER_STOP - 2400)) ] && retry_dead_infra

  # ---- orphan claims: no render worker alive -> a claim without a result is dead weight (workers reclaim only claims older than 75 min)
  if [ $((r_run + r_pd)) -eq 0 ] && [ -s $CTL/claims_live.txt ]; then
    orph=$(comm -12 $CTL/backlog.txt $CTL/claims_live.txt)
    for s in $orph; do run rm -rf $OUT/state/claims/T2_$s; done
    [ -n "$orph" ] && log "orphan claims of scenes without a worker released: $(echo $orph | wc -w)" && refresh
  fi

  # ---- (a) throttle and render waves, only once generation has stopped
  if [ $gen_waves -eq 1 ]; then
    for id in $(echo "$SQ" | awk -F'|' '$2=="ccap_render" && $3=="PENDING" {split($1,a,"_"); print a[1]}' | sort -u); do
      [ -e $CTL/raised/$id ] && continue
      [ $frz_hold -eq 1 ] && { log "throttle of render array $id not raised yet: a frz_ job is waiting for a GPU"; continue; }
      run scontrol update JobId=$id ArrayTaskThrottle=12 && { [ "$DRY" = 1 ] || touch $CTL/raised/$id; log "ArrayTaskThrottle of render array $id raised to 12 (generation stopped)"; }
    done
    un_n=$(lines $CTL/unclaimed.txt)
    if [ "$un_n" -gt 0 ] && [ $now -lt $((T_RENDER_STOP - 2100)) ] && [ $((now - LAST_WAVE)) -ge $WAVE_GAP_S ] && [ $N_WAVES -lt 8 ]; then
      if [ $frz_hold -eq 1 ]; then log "no new render wave: a frz_ job of MAIN/frozen is waiting for a GPU"
      else
        need=$(awk -v u=$un_n -v c=$cap 'BEGIN{n=u*1.1-c; if (n<0) n=0; printf "%d", n}')
        if [ "$need" -gt 0 ]; then
          k=$(( (need + PER_TASK - 1) / PER_TASK )); [ $k -gt $WAVE_MAX ] && k=$WAVE_MAX
          alive=$((r_run + r_pd)); [ $((alive + k)) -gt $MAX_RENDER_TASKS ] && k=$((MAX_RENDER_TASKS - alive))
          [ $k -ge 1 ] && submit_wave $k
        fi
      fi
    fi
  fi

  # ---- (b) post chains (ONE at a time)
  if [ $post_alive -eq 0 ] && [ $((now - LAST_POST)) -ge $POST_GAP_S ]; then
    if [ "$var_n" -ge $INTERMEDIATE_MIN_VAR ]; then submit_post 8 "intermediate, $var_n scans without variants"; sleep 30
    elif [ $((r_run + r_pd)) -eq 0 ] && { [ $gen_done -eq 1 ] || [ $now -ge $T_GEN_FORCE ]; } && [ "$bl_n" -eq 0 ]; then
      if post_chain_needed; then
        if [ $N_FINAL -ge 5 ]; then finish "INCOMPLETE_AFTER_5_FINAL_CHAINS"; break; fi
        N_FINAL=$((N_FINAL+1)); submit_post 16 "final #$N_FINAL"; sleep 30
      else finish "COMPLETE"; break; fi
    fi
  fi
  [ "$DRY" = 1 ] && { log "DRY: one cycle done"; break; }
  sleep $INTERVAL
done
log "controller exit"
exit 0
