# CONFIRM-2 clone of scripts/bouchet/ng2_lib.sh (tools/seal2_clones.py: the original text with the path / prefix substitutions of RULES, nothing else; checked by tests/test_seal2_clones.py)
# PLATES ONLY since 2026-12-03 (docs/POOL_WIDENING.md section 10): targets count accepted PLATE scenes; the plan / queue hold plate scenes only (bowl scenes that already ran are kept, not counted).
# Shared helpers of the nightgen2 chain (docs/POOL_WIDENING.md section 9).  Sourced by ng2_worker.sbatch, ng2_fin.sbatch, ng2_ctl.sh.  Bash only (no python on the login node).
# NG2_TAG="" is the real chain, NG2_TAG=dry a dry run (own state / scene dirs, same inputs).
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
NG2_TAG=${NG2_TAG:-}
ND=$S/seal2/ng${NG2_TAG:+/$NG2_TAG}        # config.env, STOP, manifest.jsonl, README, plan/, state/, gen/, var/, qa/, rejected/  (scratch: 30-day purge, small files copied to the repo)
PLAN=$S/seal2/plan                      # assets_{confirm,val,train}.jsonl, plan.json, queue.jsonl, families.json (shared by real and dry)
POOLDIR=$S/poolwide/v2                      # pool_v2_index.jsonl, asset_rejects_v2.json
COLL=$S/poolwide/collision_v2
GEN=$ND/gen; VAR=$ND/var; QA=$ND/qa; REJ=$ND/rejected; ST=$ND/state; LOGS=$S/seal2/logs
STATUS=$S/seal2/STATUS_gen.md                # the resumable status file asked for (tiny)
PFX=c2${NG2_TAG:+_$NG2_TAG}                # job names: ${PFX}_gen (array), ${PFX}_fin
QUEUE=${QUEUE:-$ND/queue.jsonl}
[ -f $QUEUE ] || QUEUE=$PLAN/queue.jsonl
mkdir -p $ND $GEN $VAR $QA $REJ $ST/claims $ST/gen $ST/ready $ST/retry $ST/dead $ST/fin $LOGS
[ -f $ND/config.env ] && source $ND/config.env
: "${DEADLINE_EPOCH:=$(date -d '2026-12-07T09:00:00-05:00' +%s)}" "${CAP_GB:=350}" "${EST_GB:=0.4}" "${NARRAY:=30}" "${CAP_RUN:=6}" "${CAP_LOW:=3}"
: "${TARGET_CONFIRM:=200}" "${TARGET_VAL:=100}" "${TARGET_TRAIN:=300}" "${GAP:=0.1 0.4}" "${WALL_MIN:=180}" "${TMAX_MIN:=40}" "${NEED_MIN:=22}" "${QUOTA_STOP_PCT:=70}" "${VARIANTS:=v3b_nom}" "${VARIANTS_HIGH:=v3b_high}" "${HIGH_SETS:=confirm val}"
st() { echo "$(date -Is) [${ROLE:-?}${SLOT:-} j${SLURM_JOB_ID:-}${SLURM_ARRAY_TASK_ID:+_$SLURM_ARRAY_TASK_ID}] $*" >> $ND/STATUS.md; [ -z "$NG2_TAG" ] && echo "$(date -Is) c2 [${ROLE:-?}] $*" >> $STATUS; echo "$*"; }

quota_pct() { timeout 60 getquota 2>/dev/null | awk '$1=="roberts:scratch" && $2=="GRP" {printf "%d", 100*$3/$4; exit}'; }

sets_done() { cat $ND/sets_done 2>/dev/null; }          # written by the finisher: names of the sets whose accepted target is reached (confirm / val / train)

stop_reason() {  # prints a reason and returns 0 when no new scene may start
  [ -e $ND/STOP ] && { echo "STOP file"; return 0; }
  [ "$(date +%s)" -ge "$DEADLINE_EPOCH" ] && { echo "deadline $(date -d @$DEADLINE_EPOCH -Is)"; return 0; }
  local dd rr; dd=$(ls $ST/dead 2>/dev/null | wc -l); rr=$(ls $ST/ready 2>/dev/null | wc -l)
  [ "$dd" -ge 12 ] && [ $((dd*3)) -gt $((rr+dd)) ] && { echo "generation failure rate too high ($dd dead of $((rr+dd)))"; return 0; }
  [ "$(sets_done | wc -w)" -ge 3 ] && { echo "all targets reached"; return 0; }
  return 1
}

in_queue() {   # prints the first queued / running job id of that name; returns 2 when squeue itself failed (scheduler outage: an empty answer then means NOTHING, a second array must not be submitted)
  local out; out=$(timeout 60 squeue -h -u "$USER" -n "$1" -t PD,R,CF -o %i 2>/dev/null) || return 2
  echo "$out" | head -1; return 0; }

queue_line() { grep -h "\"sid\": \"$1\"" $QUEUE 2>/dev/null | head -1; }
scene_dish() { queue_line "$1" | grep -o '"dish": "[a-z]*"' | head -1 | cut -d'"' -f4; }       # plate / bowl (planned = rendered: the plan names the dish)
recipe_of() { queue_line "$1" | sed -nE 's/.*"recipe": "([a-z0-9:,_]+)".*/\1/p' | grep -v '^v1$' | head -1; return 0; }     # v1 scenes: nothing (no flag)

parse_line() { echo "$1" | sed -E 's/.*"split": "([a-z]+)", "set": "([a-z]+)".*"layout": "([a-z]+)", "seed": ([0-9]+).*/\1 \3 \4 \2/'; }   # -> split layout seed set

claim_from() {   # claims (mkdir, atomic) the first unclaimed queue scene whose set is not done; prints "sid attempt split layout seed set"; returns 1 when none is left
  local k line id done
  for k in 1 2 3 4 5 6 7 8; do
    done=" $(sets_done | tr '\n' ' ') "
    line=$(awk -v claimed="$(ls $ST/claims)" -v done="$done" 'BEGIN{n=split(claimed,a,"\n"); for(i=1;i<=n;i++) c[a[i]]=1}
        {match($0,/"sid": "s[0-9]+"/); s=substr($0,RSTART+8,RLENGTH-9); match($0,/"set": "[a-z]+"/); st=substr($0,RSTART+8,RLENGTH-9);
         if(!((s ".a0") in c) && index(done, " " st " ")==0) {print $0; exit}}' $QUEUE)
    [ -z "$line" ] && return 1
    id=$(echo "$line" | sed -E 's/.*"sid": "(s[0-9]+)".*/\1/')
    if mkdir $ST/claims/$id.a0 2>/dev/null; then
      echo "${SLURM_ARRAY_JOB_ID:-$SLURM_JOB_ID}_${SLURM_ARRAY_TASK_ID:-0} $(date +%s)" > $ST/claims/$id.a0/job
      echo "$id 0 $(parse_line "$line")"
      return 0
    fi
  done
  return 1
}

next_sid() {   # retries (attempt 1) first, then the queue
  local f line
  for f in $(ls $ST/retry 2>/dev/null | sed 's/\.todo$//' | head -20); do
    if mkdir $ST/claims/$f.a1 2>/dev/null; then
      echo "${SLURM_ARRAY_JOB_ID:-$SLURM_JOB_ID}_${SLURM_ARRAY_TASK_ID:-0} $(date +%s)" > $ST/claims/$f.a1/job; rm -f $ST/retry/$f.todo
      line=$(queue_line $f)
      echo "$f 1 $(parse_line "$line")"; return 0
    fi
  done
  claim_from
}

reap_claims() {  # claims whose array task is gone and that never reached a terminal state: remove (partial scene too) so a worker can re-claim
  local live c base sid att j age
  live=$(timeout 60 squeue -h -u "$USER" -r -o %i 2>/dev/null | tr '\n' ' '; exit ${PIPESTATUS[0]}) || { st "reap skipped: squeue failed (scheduler outage?)"; return 0; }
  for c in $ST/claims/*; do
    [ -d "$c" ] || continue
    base=$(basename $c); sid=${base%.a*}; att=${base##*.a}
    [ -e $ST/ready/$sid.a$att ] && continue
    [ -e $ST/dead/$sid.a$att ] && continue
    j=$(awk '{print $1}' $c/job 2>/dev/null); age=$(( $(date +%s) - $(awk '{print $2}' $c/job 2>/dev/null || echo 0) ))
    if [ -n "$j" ] && ! echo " $live" | grep -q " $j " && [ "$age" -gt 120 ]; then
      st "reap stale claim $base (job $j gone)"
      [ -e $GEN/scans/$sid/gt.json ] || rm -rf $GEN/scans/$sid $GEN/scans/$sid.tmp $GEN/specs/$sid $GEN/raw/$sid
      rm -rf $c
    fi
  done
}

other_gpu_pending() {   # 0 (true) when another MAIN GPU job (lowring_render, plating_gen, splat_*, name3d_*) is pending: we then drop to CAP_LOW
  squeue -h -u "$USER" -t PD -o '%j' 2>/dev/null | grep -E '^(lowring_render|plating_gen|splat_|name3d_)' | grep -q .
}
