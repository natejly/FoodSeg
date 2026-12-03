# Shared helpers of the overnight generation chain (docs/NIGHTGEN.md). Sourced by nightgen_worker.sbatch, nightgen_fin.sbatch, nightgen_ctl.sh.
# NG_TAG="" is the real chain, NG_TAG=dry a dry run (own state dirs, same plan / split files).  No python on the login node: only bash here.
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
NG_TAG=${NG_TAG:-}
PLANDIR=$P/nightgen                       # SPLIT.json, plan.json, assets_<split>.jsonl, queue.jsonl (shared by real and dry)
ND=$PLANDIR${NG_TAG:+/$NG_TAG}            # STATUS.md, manifest.jsonl, STOP, config.env (project: tiny files only, the project file count is near its limit)
SD=$S/nightgen${NG_TAG:+/$NG_TAG}         # scenes + state (scratch)
PFX=nightgen${NG_TAG:+_$NG_TAG}           # job name prefix: ${PFX}_w<slot>, ${PFX}_fin
GEN=$SD/gen; VAR=$SD/var; QA=$SD/qa; REJ=$SD/rejected; ST=$SD/state; LOGS=$S/nightgen/logs
QUEUE=${QUEUE:-$ND/queue.jsonl}
[ -f $QUEUE ] || QUEUE=$PLANDIR/queue.jsonl
QUEUE_V2=${QUEUE_V2:-$PLANDIR/queue_v2.jsonl}   # recipe-v2 scene family (docs/SIM_V2.md): entries carry "recipe": "v2"; only used when the caller sets NG_RECIPE_AWARE=1 (the worker of this code dir)
mkdir -p $ND $GEN $VAR $QA $REJ $ST/claims $ST/gen $ST/ready $ST/retry $ST/dead $ST/fin $LOGS
[ -f $ND/config.env ] && source $ND/config.env
: "${DEADLINE_EPOCH:=$(date -d '2026-12-03T09:00:00-05:00' +%s)}" "${CAP_SCENES:=1000}" "${CAP_GB:=500}" "${EST_GB:=0.5}" "${NSLOTS:=6}"
: "${V2_FIRST:=60}" "${V2_RATIO:=1}" "${V1T_BASE:=0}" "${GAP:=0.1 0.4}" "${WALL_MIN:=180}" "${TMAX_MIN:=40}" "${NEED_MIN:=22}" "${QUOTA_STOP_PCT:=70}"
st() { echo "$(date -Is) [${ROLE:-?}${SLOT:-} j${SLURM_JOB_ID:-}] $*" >> $ND/STATUS.md; echo "$*"; }

n_claims() { ls $ST/claims 2>/dev/null | grep -c '\.a0$' || true; }

quota_pct() {   # scratch group usage in percent of quota (getquota "Quota Summary" row); empty when unreadable
  timeout 60 getquota 2>/dev/null | awk '$1=="roberts:scratch" && $2=="GRP" {printf "%d", 100*$3/$4; exit}'
}

stop_reason() {  # prints a reason and returns 0 when the chain must not start new scenes
  [ -e $ND/STOP ] && { echo "STOP file"; return 0; }
  [ "$(date +%s)" -ge "$DEADLINE_EPOCH" ] && { echo "deadline $(date -d @$DEADLINE_EPOCH -Is)"; return 0; }
  local n dd rr; n=$(n_claims)
  dd=$(ls $ST/dead 2>/dev/null | wc -l); rr=$(ls $ST/ready 2>/dev/null | wc -l)
  [ "$dd" -ge 12 ] && [ $((dd*3)) -gt $((rr+dd)) ] && { echo "generation failure rate too high ($dd dead of $((rr+dd)))"; return 0; }
  [ "$n" -ge "$CAP_SCENES" ] && { echo "scene cap $CAP_SCENES reached"; return 0; }
  awk -v n="$n" -v e="$EST_GB" -v c="$CAP_GB" 'BEGIN{exit !(n*e>=c)}' && { echo "GB cap $CAP_GB (est $EST_GB GB/scene x $n claimed)"; return 0; }
  return 1
}

queue_line() { grep -h "\"sid\": \"$1\"" $QUEUE $QUEUE_V2 2>/dev/null | head -1; }    # a scene's queue line (v1 queue first)
recipe_of() {   # sid -> "v2" for scenes of the recipe-v2 queue when the caller is recipe-aware (NG_RECIPE_AWARE=1), else nothing
  [ "${NG_RECIPE_AWARE:-0}" = 1 ] && [ -f $QUEUE_V2 ] && grep -h "\"sid\": \"$1\"" $QUEUE_V2 2>/dev/null | sed -nE 's/.*"recipe": "([a-z0-9:,_]+)".*/\1/p' | head -1
  return 0
}

claim_from() {   # queue file: claims (mkdir, atomic) its first unclaimed scene and prints "sid attempt split layout seed"; returns 1 when the file has none left
  local q=$1 k sid id
  for k in 1 2 3 4 5 6 7 8; do
    sid=$(awk -v claimed="$(ls $ST/claims)" 'BEGIN{n=split(claimed,a,"\n"); for(i=1;i<=n;i++) c[a[i]]=1} {match($0,/"sid": "s[0-9]+"/); s=substr($0,RSTART+8,RLENGTH-9); if(!((s ".a0") in c)) {print $0; exit}}' $q)
    [ -z "$sid" ] && return 1
    id=$(echo "$sid" | sed -E 's/.*"sid": "(s[0-9]+)".*/\1/')
    if mkdir $ST/claims/$id.a0 2>/dev/null; then
      echo "$SLURM_JOB_ID $(date +%s)" > $ST/claims/$id.a0/job
      echo "$id 0 $(echo "$sid" | sed -E 's/.*"split": "([a-z]+)".*"layout": "([a-z]+)".*"seed": ([0-9]+).*/\1 \2 \3/')"; return 0
    fi
  done
  return 1
}

next_sid() {   # claims and prints "sid attempt split layout seed" of the next scene; retries (attempt 1) first; returns 1 when nothing is left.
  # Recipe-aware callers (NG_RECIPE_AWARE=1, docs/SIM_V2.md) also draw from $QUEUE_V2: its first V2_FIRST scenes (v2 val / held-out) before anything else, then V2_RATIO v2 scenes per
  # v1 TRAIN scene claimed since the switch (V1T_BASE = s91* claims at the switch); each queue falls back to the other when empty.  Old callers see the v1 queue only.
  local f line c2 t1
  for f in $(ls $ST/retry 2>/dev/null | sed 's/\.todo$//' | head -20); do
    if mkdir $ST/claims/$f.a1 2>/dev/null; then
      echo "$SLURM_JOB_ID $(date +%s)" > $ST/claims/$f.a1/job; rm -f $ST/retry/$f.todo
      line=$(queue_line $f)
      echo "$f 1 $(echo "$line" | sed -E 's/.*"split": "([a-z]+)".*"layout": "([a-z]+)".*"seed": ([0-9]+).*/\1 \2 \3/')"; return 0
    fi
  done
  if [ "${NG_RECIPE_AWARE:-0}" = 1 ] && [ -f $QUEUE_V2 ]; then
    c2=$(ls $ST/claims | grep -c '^s9[567][0-9]*\.a0$' || true); t1=$(( $(ls $ST/claims | grep -c '^s91[0-9]*\.a0$' || true) - V1T_BASE )); [ $t1 -lt 0 ] && t1=0
    if [ "$c2" -lt $((V2_FIRST + t1 * V2_RATIO)) ]; then claim_from $QUEUE_V2 && return 0; fi
    claim_from $QUEUE && return 0
    claim_from $QUEUE_V2 && return 0
    return 1
  fi
  claim_from $QUEUE
}

in_queue() { squeue -h -u "$USER" -n "$1" -t PD,R,CF -o %i 2>/dev/null | head -1; }

reap_claims() {  # claims whose job is gone and that never reached a terminal state: remove (partial scene too) so a worker can re-claim; run at worker start
  local live c base sid att j age
  live=$(squeue -h -u "$USER" -o %i 2>/dev/null | tr '\n' ' ')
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
