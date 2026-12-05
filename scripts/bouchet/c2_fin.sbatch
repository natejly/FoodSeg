#!/bin/bash
# CONFIRM-2 clone of scripts/bouchet/ng2_fin.sbatch (tools/seal2_clones.py: the original text with the path / prefix substitutions of RULES, nothing else; checked by tests/test_seal2_clones.py)
#SBATCH --job-name=c2_fin
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=6
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --nice=300
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/%x-%j.out
# nightgen2 CPU finisher (self-resubmitting 4 h links, successor submitted at the START with --dependency=afterany, like nightgen_fin).  Loop:
#   QA gate (synth.qa_gate, label volume vs rendered-mesh volume = D1_volume_vs_asset, item overlap, floating, colour ...) on ready scenes;
#   pass: sensor variant(s) from the SAME render (eval.lidarsim_make, nominal v3b = preset v3b_nom; the iphone_v2 scan is the batch output) + manifest row;
#   fail: scan -> rejected/<sid>.a<k>/ with reason.txt, ONE retry with seed + 1000 (queued for the GPU array), second failure final.
# Also the watchdog: when no ng2_gen job is queued / running and work remains (queue not exhausted, sets not done, no STOP), it submits ONE new array (cap %6).
# Stops by itself: STOP file, all three set targets reached, or the guards of ng2_lib.sh (scratch quota, failure rate); drains the scenes in flight first.
# PLATES ONLY (docs/POOL_WIDENING.md section 10): targets count accepted PLATE scenes; CONFIRM + val plate scenes also get the lidar_v3b HIGH-bias variant (v3b_high, from the same render, next to v3b_nom),
# train and bowl scenes only the nominal one; a rejected BOWL scene gets no retry; the manifest rows carry `dish`; lists $ND/lists/<set>_plate_accepted.{txt,jsonl} are refreshed with the manifest.
# THIS CHAIN GENERATES AND QA-CHECKS ONLY: no segmentation / volume / naming / correction method is run on the CONFIRM set (sealed).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
export NG2_TAG=${NG2_TAG:-}
source /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/ng${NG2_TAG:+/$NG2_TAG}/config.env
CODE=$CODE_DIR
source $CODE/scripts/bouchet/c2_lib.sh
ROLE=f; SLOT=
T0=$(date +%s); END=$((T0 + 4*3600 - 600)); STOPPED_AT=0
trap 'rc=$?; st "exit rc=$rc"' EXIT
trap 'exit 143' TERM
st "start code $(cut -c1-8 $CODE/COMMIT) variants $VARIANTS"
export NG2_TAG
NEXT=$(sbatch --parsable --job-name=${PFX}_fin --dependency=afterany:$SLURM_JOB_ID --begin=now+30 --export=ALL $CODE/scripts/bouchet/c2_fin.sbatch 2>&1)
st "successor $NEXT submitted"
module load miniconda; source activate $P/envs/thesis
export PYTHONPATH=$CODE/pipeline OMP_NUM_THREADS=2
cd $CODE/pipeline
export TZ=America/New_York
POOLJ=$S/poolwide/v2/pool_v2.json; FAMJ=$PLAN/families.json; SPLITV1=$PLAN/SPLIT_v1.json
MF=$ND/manifest.jsonl; LISTS=$ND/lists; ALLV="$VARIANTS,$VARIANTS_HIGH"; MODP="python -m eval.poolwide_ng2_manifest"
TG="confirm=$TARGET_CONFIRM,val=$TARGET_VAL,train=$TARGET_TRAIN"

pending() { for f in $(ls $ST/ready 2>/dev/null); do [ -e $ST/fin/$f ] || echo $f; done; }
inflight() { local n=0 c base; for c in $ST/claims/*; do [ -d $c ] || continue; base=$(basename $c); [ -e $ST/gen/$base.json ] || n=$((n+1)); done; echo $((n + $(ls $ST/retry 2>/dev/null | wc -l))); }   # rendering now + retries waiting (a finished attempt has a gen json)
row() { python -m eval.poolwide_ng2_manifest row --sid $1 --attempt $2 --status $3 --gen $GEN --qa $QA --var $VAR --plan $PLAN/plan.json --state $ST --out $MF \
          --families $FAMJ --pool $POOLJ --split-v1 $SPLITV1 --variants $ALLV --scripts-dir $CODE/scripts/bouchet "${@:4}" 2>> $LOGS/fin_err.log; }
reconcile() { $MODP reconcile --manifest $MF --var $VAR --variants $ALLV --lists $LISTS 2>> $LOGS/fin_err.log; }   # single writer: this loop only

want_variants() {   # sid -> comma list of the sensor variants this scene gets: nominal for all, HIGH also for CONFIRM / val PLATE scenes; none for train once the storage guard fired
  local ss d v; ss=$(scene_set $1); d=$(scene_dish $1); v=$VARIANTS
  [ "$ss" = train ] && [ -e $ND/no_v3b_train ] && { echo ""; return; }
  if [ "$d" = plate ] && echo " $HIGH_SETS " | grep -q " $ss "; then v="$v,$VARIANTS_HIGH"; fi
  echo "$v"
}

make_one() {   # sid: sensor variants of one scene from the kept render (background job)
  local f v; f=$(mktemp $ST/f_XXXX.txt); echo $1 > $f
  v=$(want_variants $1)
  [ -n "$v" ] && python -m eval.lidarsim_make --gen $GEN --scenes $f --out $VAR --variants $v >> $LOGS/fin_make_$1.log 2>&1
  rm -f $f
}
scene_set() { grep -h "\"sid\": \"$1\"" $QUEUE 2>/dev/null | grep -o '"set": "[a-z]*"' | head -1 | cut -d'"' -f4; }

handle_batch() {   # names like s990000.a0
  local names=("$@") dirs="" n sid att r t1 secs miss v c ss
  declare -A V; local pass=() mkp=()
  for n in "${names[@]}"; do dirs="$dirs $GEN/scans/${n%.a*}"; done
  st "qa gate on ${#names[@]} scenes: ${names[*]}"
  python -m synth.qa_gate $dirs --out $QA --assets $POOLDIR/pool_v2_index.jsonl >> $LOGS/fin_qa.log 2>&1
  t1=$(date +%s)
  for n in "${names[@]}"; do
    sid=${n%.a*}
    V[$n]=$(python -m eval.nightgen_manifest verdict --qa $QA --sid $sid 2>> $LOGS/fin_err.log)
    if [ "${V[$n]}" = pass ]; then make_one $sid & mkp+=($!); pass+=($n); fi
  done
  [ ${#mkp[@]} -gt 0 ] && wait "${mkp[@]}"          # only the variant jobs of this batch (NOT the background backfill_high shards)
  secs=$(( $(date +%s) - t1 ))
  for n in "${names[@]}"; do
    sid=${n%.a*}; att=${n##*.a}; r=${V[$n]}
    if [ "$r" = pass ]; then
      miss=""
      for v in $(want_variants $sid | tr ',' ' '); do [ -f $VAR/$v/$sid/gt.json ] || miss="$miss $v"; done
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
      if [ "$att" -eq 0 ] && [ "$(scene_dish $sid)" = plate ]; then touch $ST/retry/$sid.todo; st "$sid queued for one retry with a new seed"
      elif [ "$att" -eq 0 ]; then st "$sid is a bowl scene (out of scope): no retry"; fi
    fi
  done
}

storage_guard() {   # projected total kept data = kept + remaining PLATE scenes x EST_GB; if it exceeds CAP_GB the train scenes are finalized without the v3b variants
  local gb rem tot; gb=$($MODP progress --manifest $MF --state $ST --targets $TG | sed -E 's/.* ([0-9.]+) GB kept.*/\1/')
  rem=$($MODP remaining --manifest $MF --targets $TG 2>> $LOGS/fin_err.log)
  tot=$(awk -v g="$gb" -v r="${rem:-0}" -v e="$EST_GB" 'BEGIN{printf "%.0f", g + r*e}')
  if [ "$tot" -gt "$CAP_GB" ] && [ ! -e $ND/no_v3b_train ]; then touch $ND/no_v3b_train; st "projected ${tot} GB > cap ${CAP_GB} GB: train scenes are finalized WITHOUT the v3b variants from now on"; fi
  awk -v g="$gb" -v c="$CAP_GB" 'BEGIN{exit !(g>=c)}' && { touch $ND/STOP; st "kept data ${gb} GB >= cap $CAP_GB: STOP written"; }
}

watchdog() {   # one array at a time; a failing squeue (scheduler outage) is NOT "nothing queued"
  stop_reason >/dev/null && return
  local q rc; q=$(in_queue ${PFX}_gen); rc=$?
  [ $rc -eq 2 ] && { st "watchdog: squeue failed (scheduler outage?), nothing submitted"; return; }
  [ -n "$q" ] && return
  local left; left=$(awk -v claimed="$(ls $ST/claims)" -v done=" $(sets_done | tr '\n' ' ') " 'BEGIN{n=split(claimed,a,"\n"); for(i=1;i<=n;i++) c[a[i]]=1}
      {match($0,/"sid": "s[0-9]+"/); s=substr($0,RSTART+8,RLENGTH-9); match($0,/"set": "[a-z]+"/); t=substr($0,RSTART+8,RLENGTH-9); if(!((s ".a0") in c) && index(done," " t " ")==0) k++} END{print k+0}' $QUEUE)
  left=$(( left + $(ls $ST/retry 2>/dev/null | wc -l) ))
  if [ "$left" -gt 0 ]; then
    local W; W=$(sbatch --parsable --job-name=${PFX}_gen --array=0-$((NARRAY-1))%$CAP_RUN --export=ALL $CODE/scripts/bouchet/c2_gen.sbatch 2>&1); st "watchdog: no ${PFX}_gen job queued, $left scenes left: submitted array $W (cap %$CAP_RUN)"
  fi
}

backfill_high() {   # one-off per finisher link: v3b_high for the accepted PLATE scenes of HIGH_SETS that lack it (made before it was switched on), 3 CPU shards, idempotent (lidarsim_make skips existing)
  local s f n=0; f=$ST/backfill_high.txt; : > $f
  for s in $HIGH_SETS; do for sid in $(cat $LISTS/${s}_plate_accepted.txt 2>/dev/null); do [ -f $VAR/$VARIANTS_HIGH/$sid/gt.json ] || echo $sid >> $f; done; done
  n=$(wc -l < $f); [ "$n" -gt 0 ] || return 0
  st "backfill: $VARIANTS_HIGH for $n accepted plate scenes of [$HIGH_SETS] (3 shards, CPU)"
  for k in 0 1 2; do python -m eval.lidarsim_make --gen $GEN --scenes $f --out $VAR --variants $VARIANTS_HIGH --shard $k/3 >> $LOGS/fin_backfill_$k.log 2>&1 & done
}

reconcile | while read -r l; do st "$l"; done          # adds dish / counts_toward_target to every row (first link after the plates-only switch), refreshes the lists
$MODP progress --manifest $MF --state $ST --targets $TG --sets-done $ND/sets_done > /dev/null 2>> $LOGS/fin_err.log
backfill_high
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
      wait; reconcile >> $LOGS/fin_err.log; $MODP report --manifest $MF --out $ND/report >> $LOGS/fin_err.log 2>&1
      scancel $NEXT 2>/dev/null; scancel -n ${PFX}_gen 2>/dev/null; st "chain ended (successor $NEXT cancelled, array cancelled)"; exit 0
    fi
  fi
  if [ $(( $(date +%s) - LASTPROG )) -gt 900 ]; then
    LASTPROG=$(date +%s)
    st "progress: $(python -m eval.poolwide_ng2_manifest progress --manifest $MF --state $ST --targets $TG --sets-done $ND/sets_done) | in flight $(inflight)"
    Q=$(quota_pct); [ -n "$Q" ] && [ "$Q" -ge "$QUOTA_STOP_PCT" ] && { touch $ND/STOP; st "scratch at $Q %: STOP written"; }
    reconcile | while read -r l; do st "$l"; done
    storage_guard
  fi
  if [ $(( END - $(date +%s) )) -lt 0 ]; then st "wall time used; successor continues"; exit 0; fi
  sleep 45
done
