#!/bin/bash
#SBATCH --job-name=ng2_fin
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=6
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --nice=300
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/nightgen2/logs/%x-%j.out
# nightgen2 CPU finisher (self-resubmitting 4 h links, successor submitted at the START with --dependency=afterany, like nightgen_fin).  Loop:
#   QA gate (synth.qa_gate, label volume vs rendered-mesh volume = D1_volume_vs_asset, item overlap, floating, colour ...) on ready scenes;
#   pass: sensor variant(s) from the SAME render (eval.lidarsim_make, nominal v3b = preset v3b_nom; the iphone_v2 scan is the batch output) + manifest row;
#   fail: scan -> rejected/<sid>.a<k>/ with reason.txt, ONE retry with seed + 1000 (queued for the GPU array), second failure final.
# Also the watchdog: when no ng2_gen job is queued / running and work remains (queue not exhausted, sets not done, no STOP), it submits ONE new array (cap %6).
# Stops by itself: STOP file, all three set targets reached, or the guards of ng2_lib.sh (scratch quota, failure rate); drains the scenes in flight first.
# THIS CHAIN GENERATES AND QA-CHECKS ONLY: no segmentation / volume / naming / correction method is run on the CONFIRM set (sealed).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
export NG2_TAG=${NG2_TAG:-}
source /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/nightgen2${NG2_TAG:+/$NG2_TAG}/config.env
CODE=$CODE_DIR
source $CODE/scripts/bouchet/ng2_lib.sh
ROLE=f; SLOT=
T0=$(date +%s); END=$((T0 + 4*3600 - 600)); STOPPED_AT=0
trap 'rc=$?; st "exit rc=$rc"' EXIT
trap 'exit 143' TERM
st "start code $(cut -c1-8 $CODE/COMMIT) variants $VARIANTS"
export NG2_TAG
NEXT=$(sbatch --parsable --job-name=${PFX}_fin --dependency=afterany:$SLURM_JOB_ID --begin=now+30 --export=ALL $CODE/scripts/bouchet/ng2_fin.sbatch 2>&1)
st "successor $NEXT submitted"
module load miniconda; source activate $P/envs/thesis
export PYTHONPATH=$CODE/pipeline OMP_NUM_THREADS=2
cd $CODE/pipeline
export TZ=America/New_York
POOLJ=$S/poolwide/v2/pool_v2.json; FAMJ=$PLAN/families.json; SPLITV1=$S/nightgen2/inputs/SPLIT_v1.json
MF=$ND/manifest.jsonl
TG="confirm=$TARGET_CONFIRM,val=$TARGET_VAL,train=$TARGET_TRAIN"

pending() { for f in $(ls $ST/ready 2>/dev/null); do [ -e $ST/fin/$f ] || echo $f; done; }
inflight() { local n=0 c base; for c in $ST/claims/*; do [ -d $c ] || continue; base=$(basename $c); [ -e $ST/ready/$base ] || [ -e $ST/dead/$base ] || n=$((n+1)); done; echo $n; }
row() { python -m eval.poolwide_ng2_manifest row --sid $1 --attempt $2 --status $3 --gen $GEN --qa $QA --var $VAR --plan $PLAN/plan.json --state $ST --out $MF \
          --families $FAMJ --pool $POOLJ --split-v1 $SPLITV1 --variants $VARIANTS --scripts-dir $CODE/scripts/bouchet "${@:4}" 2>> $LOGS/fin_err.log; }

make_one() {   # sid set: sensor variants of one scene from the kept render (background job)
  local f v; f=$(mktemp $ST/f_XXXX.txt); echo $1 > $f
  v=$VARIANTS; [ "$2" = train ] && [ -e $ND/no_v3b_train ] && v=""
  [ -n "$v" ] && python -m eval.lidarsim_make --gen $GEN --scenes $f --out $VAR --variants $v >> $LOGS/fin_make_$1.log 2>&1
  rm -f $f
}
scene_set() { grep -h "\"sid\": \"$1\"" $QUEUE 2>/dev/null | grep -o '"set": "[a-z]*"' | head -1 | cut -d'"' -f4; }

handle_batch() {   # names like s990000.a0
  local names=("$@") dirs="" n sid att r t1 secs miss v c ss
  declare -A V; local pass=()
  for n in "${names[@]}"; do dirs="$dirs $GEN/scans/${n%.a*}"; done
  st "qa gate on ${#names[@]} scenes: ${names[*]}"
  python -m synth.qa_gate $dirs --out $QA --assets $POOLDIR/pool_v2_index.jsonl >> $LOGS/fin_qa.log 2>&1
  t1=$(date +%s)
  for n in "${names[@]}"; do
    sid=${n%.a*}
    V[$n]=$(python -m eval.nightgen_manifest verdict --qa $QA --sid $sid 2>> $LOGS/fin_err.log)
    if [ "${V[$n]}" = pass ]; then make_one $sid $(scene_set $sid) & pass+=($n); fi
  done
  wait
  secs=$(( $(date +%s) - t1 ))
  for n in "${names[@]}"; do
    sid=${n%.a*}; att=${n##*.a}; r=${V[$n]}
    if [ "$r" = pass ]; then
      miss=""; ss=$(scene_set $sid)
      if ! { [ "$ss" = train ] && [ -e $ND/no_v3b_train ]; }; then for v in ${VARIANTS//,/ }; do [ -f $VAR/$v/$sid/gt.json ] || miss="$miss $v"; done; fi
      if [ -z "$miss" ]; then
        rm -f $LOGS/fin_make_$sid.log
        row $sid $att accepted --fin-secs $secs; st "$sid a$att accepted (qa pass, variants ${VARIANTS} ${secs}s for ${#pass[@]} scenes)"; touch $ST/fin/$n
      else
        c=$(( $(cat $ST/finfail_$sid 2>/dev/null || echo 0) + 1 )); echo $c > $ST/finfail_$sid
        st "$sid a$att finalize missing:$miss (try $c)"
        if [ $c -ge 2 ]; then row $sid $att finalize_failed --fin-secs $secs; touch $ST/fin/$n; fi
      fi
    else
      st "$sid a$att QA $r"
      mkdir -p $REJ/$sid.a$att
      mv $GEN/scans/$sid $REJ/$sid.a$att/scan; cp -p $QA/$sid.json $REJ/$sid.a$att/qa.json 2>/dev/null; cp -rp $GEN/specs/$sid $REJ/$sid.a$att/spec 2>/dev/null
      echo "$r" > $REJ/$sid.a$att/reason.txt
      row $sid $att rejected --rejected $REJ/$sid.a$att
      rm -rf $GEN/raw/$sid $GEN/specs/$sid $QA/$sid.json $VAR/*/$sid
      touch $ST/fin/$n
      if [ "$att" -eq 0 ]; then touch $ST/retry/$sid.todo; st "$sid queued for one retry with a new seed"; fi
    fi
  done
}

storage_guard() {   # projected total kept data = kept + remaining scenes x EST_GB; if it exceeds CAP_GB the train scenes are finalized without the v3b variant
  local gb rem tot; gb=$(python -m eval.poolwide_ng2_manifest progress --manifest $MF --state $ST --targets $TG | sed -E 's/.* ([0-9.]+) GB kept.*/\1/')
  rem=$(python - <<PY
import json
t={"confirm":$TARGET_CONFIRM,"val":$TARGET_VAL,"train":$TARGET_TRAIN}
c={}
for l in open("$MF"):
    r=json.loads(l)
    if r["status"]=="accepted": c[r["set"]]=c.get(r["set"],0)+1
print(sum(max(t[k]-c.get(k,0),0) for k in t))
PY
)
  tot=$(awk -v g="$gb" -v r="$rem" -v e="$EST_GB" 'BEGIN{printf "%.0f", g + r*e}')
  if [ "$tot" -gt "$CAP_GB" ] && [ ! -e $ND/no_v3b_train ]; then touch $ND/no_v3b_train; st "projected ${tot} GB > cap ${CAP_GB} GB: train scenes are finalized WITHOUT the v3b variant from now on"; fi
  awk -v g="$gb" -v c="$CAP_GB" 'BEGIN{exit !(g>=c)}' && { touch $ND/STOP; st "kept data ${gb} GB >= cap $CAP_GB: STOP written"; }
}

watchdog() {   # one array at a time
  if ! stop_reason >/dev/null && [ -z "$(in_queue ${PFX}_gen)" ]; then
    local left; left=$(awk -v claimed="$(ls $ST/claims)" -v done=" $(sets_done | tr '\n' ' ') " 'BEGIN{n=split(claimed,a,"\n"); for(i=1;i<=n;i++) c[a[i]]=1}
        {match($0,/"sid": "s[0-9]+"/); s=substr($0,RSTART+8,RLENGTH-9); match($0,/"set": "[a-z]+"/); t=substr($0,RSTART+8,RLENGTH-9); if(!((s ".a0") in c) && index(done," " t " ")==0) k++} END{print k+0}' $QUEUE)
    left=$(( left + $(ls $ST/retry 2>/dev/null | wc -l) ))
    if [ "$left" -gt 0 ]; then
      local W; W=$(sbatch --parsable --job-name=${PFX}_gen --array=0-$((NARRAY-1))%$CAP_RUN --export=ALL $CODE/scripts/bouchet/ng2_worker.sbatch 2>&1); st "watchdog: no ${PFX}_gen job queued, $left scenes left: submitted array $W (cap %$CAP_RUN)"
    fi
  fi
}

LASTPROG=0
while :; do
  watchdog
  for d in $(ls $ST/dead 2>/dev/null); do   # scenes whose generation failed twice: a manifest row, nothing to finalize
    [ -e $ST/fin/dead_$d ] || { row ${d%.a*} ${d##*.a} gen_failed; touch $ST/fin/dead_$d; st "${d%.a*} generation failed twice (manifest row gen_failed)"; }
  done
  mapfile -t PEND < <(pending | head -8)
  if [ ${#PEND[@]} -gt 0 ]; then
    handle_batch "${PEND[@]}"
    python -m eval.poolwide_ng2_manifest progress --manifest $MF --state $ST --targets $TG --sets-done $ND/sets_done > /dev/null 2>> $LOGS/fin_err.log
    continue
  fi
  if R=$(stop_reason); then
    [ $STOPPED_AT -eq 0 ] && { STOPPED_AT=$(date +%s); st "stop condition: $R; draining"; }
    if [ "$(inflight)" -eq 0 ] || [ $(( $(date +%s) - STOPPED_AT )) -gt 2400 ]; then
      st "FINAL: $(python -m eval.poolwide_ng2_manifest progress --manifest $MF --state $ST --targets $TG --sets-done $ND/sets_done)"
      python -m eval.poolwide_ng2_manifest report --manifest $MF --out $ND/report >> $LOGS/fin_err.log 2>&1
      scancel $NEXT 2>/dev/null; scancel -n ${PFX}_gen 2>/dev/null; st "chain ended (successor $NEXT cancelled, array cancelled)"; exit 0
    fi
  fi
  if [ $(( $(date +%s) - LASTPROG )) -gt 900 ]; then
    LASTPROG=$(date +%s)
    st "progress: $(python -m eval.poolwide_ng2_manifest progress --manifest $MF --state $ST --targets $TG --sets-done $ND/sets_done) | in flight $(inflight)"
    Q=$(quota_pct); [ -n "$Q" ] && [ "$Q" -ge "$QUOTA_STOP_PCT" ] && { touch $ND/STOP; st "scratch at $Q %: STOP written"; }
    storage_guard
  fi
  if [ $(( END - $(date +%s) )) -lt 0 ]; then st "wall time used; successor continues"; exit 0; fi
  sleep 45
done
