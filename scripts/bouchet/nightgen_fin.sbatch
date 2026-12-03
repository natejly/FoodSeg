#!/bin/bash
#SBATCH --job-name=nightgen_fin
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=6
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --nice=300
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/nightgen/logs/%x-%j.out
# The CPU finisher chain (one link at a time, self-resubmitting like the workers: successor submitted at start with --dependency=afterany).
# Loop: QA gate on freshly rendered scenes -> pass: finalize the sensor variants from the same render (eval.tdsim_make: tdm = matched-structure TrueDepth 640x480,
# tdclean = clean 640x480, lidclean = clean 256x192; the iphone_v2 LiDAR scan is already the batch output) + manifest row; fail: scan moved to rejected/, one retry
# with a new seed (queued for the GPU workers), second failure final.  Also the watchdog of the worker chains (re-submits a slot with no job queued).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
export NG_TAG=${NG_TAG:-}
source $P/nightgen${NG_TAG:+/$NG_TAG}/config.env
CODE=$CODE_DIR
source $CODE/scripts/bouchet/nightgen_lib.sh
ROLE=f; SLOT=
VARIANTS=${VARIANTS:-tdm,tdclean,lidclean}
T0=$(date +%s); END=$((T0 + 4*3600 - 600)); STOPPED_AT=0
trap 'rc=$?; st "exit rc=$rc"' EXIT
trap 'exit 143' TERM
st "start code $(cut -c1-8 $CODE/COMMIT) variants $VARIANTS"
export SLOT_NONE=1 NG_TAG
NEXT=$(sbatch --parsable --job-name=${PFX}_fin --dependency=afterany:$SLURM_JOB_ID --begin=now+30 --export=ALL $CODE/scripts/bouchet/nightgen_fin.sbatch 2>&1)
st "successor $NEXT submitted"
module load miniconda; source activate $P/envs/thesis
export PYTHONPATH=$CODE/pipeline OMP_NUM_THREADS=2
cd $CODE/pipeline
export TZ=America/New_York

pending() { for f in $(ls $ST/ready 2>/dev/null); do [ -e $ST/fin/$f ] || echo $f; done; }
inflight() { local n=0 c base; for c in $ST/claims/*; do [ -d $c ] || continue; base=$(basename $c); [ -e $ST/ready/$base ] || [ -e $ST/dead/$base ] || n=$((n+1)); done; echo $n; }
row() { python -m eval.nightgen_manifest row --sid $1 --attempt $2 --status $3 --gen $GEN --qa $QA --var $VAR --plan $PLANDIR/plan.json --state $ST --out $ND/manifest.jsonl \
          --variants $VARIANTS --scripts-dir $CODE/scripts/bouchet "${@:4}" 2>> $LOGS/fin_err.log; }

make_one() {   # sid: finalize the sensor variants of one scene (own scenes file, runs in the background)
  local f; f=$(mktemp $ST/f_XXXX.txt); echo $1 > $f
  python -m eval.tdsim_make --gen $GEN --scenes $f --out $VAR --variants $VARIANTS >> $LOGS/fin_make_$1.log 2>&1; rm -f $f
}

handle_batch() {   # names like s930000.a0; QA once, finalize the passing scenes in parallel (3 variants x ~25 s each), rows written here one by one
  local names=("$@") dirs="" n sid att r t1 secs miss v c
  declare -A V; local pass=()
  for n in "${names[@]}"; do dirs="$dirs $GEN/scans/${n%.a*}"; done
  st "qa gate on ${#names[@]} scenes: ${names[*]}"
  python -m synth.qa_gate $dirs --out $QA --assets $P/mf3dplate/assets_mf3d.jsonl >> $LOGS/fin_qa.log 2>&1
  t1=$(date +%s)
  for n in "${names[@]}"; do
    sid=${n%.a*}; att=${n##*.a}
    V[$n]=$(python -m eval.nightgen_manifest verdict --qa $QA --sid $sid 2>> $LOGS/fin_err.log)
    if [ "${V[$n]}" = pass ]; then make_one $sid & pass+=($n); fi
  done
  wait
  secs=$(( $(date +%s) - t1 ))
  for n in "${names[@]}"; do
    sid=${n%.a*}; att=${n##*.a}; r=${V[$n]}
    if [ "$r" = pass ]; then
      miss=""; for v in ${VARIANTS//,/ }; do [ -f $VAR/$v/$sid/gt.json ] || miss="$miss $v"; done
      if [ -z "$miss" ]; then
        rm -f $LOGS/fin_make_$sid.log
        row $sid $att accepted --fin-secs $secs; st "$sid a$att accepted (qa pass, batch finalize ${secs}s for ${#pass[@]} scenes)"; touch $ST/fin/$n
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

LASTPROG=0
while :; do
  # watchdog: every worker slot must have a job queued or running (the chain resubmits itself; this covers a lost link)
  if ! stop_reason >/dev/null; then
    for k in $(seq 0 $((NSLOTS-1))); do
      if [ -z "$(in_queue ${PFX}_w$k)" ] && [ "$(cat $ST/slot$k.crash 2>/dev/null || echo 0)" -lt 3 ]; then
        export SLOT=$k; W=$(sbatch --parsable --job-name=${PFX}_w$k --export=ALL $CODE/scripts/bouchet/nightgen_worker.sbatch 2>&1); st "watchdog: slot $k had no job, submitted $W"
      fi
    done
  fi
  for d in $(ls $ST/dead 2>/dev/null); do   # scenes whose generation failed twice: a manifest row, nothing to finalize
    [ -e $ST/fin/dead_$d ] || { row ${d%.a*} ${d##*.a} gen_failed; touch $ST/fin/dead_$d; st "${d%.a*} generation failed twice (manifest row gen_failed)"; }
  done
  mapfile -t PEND < <(pending | head -8)
  if [ ${#PEND[@]} -gt 0 ]; then handle_batch "${PEND[@]}"; continue; fi
  if R=$(stop_reason); then
    [ $STOPPED_AT -eq 0 ] && { STOPPED_AT=$(date +%s); st "stop condition: $R; draining"; }
    if [ "$(inflight)" -eq 0 ] || [ $(( $(date +%s) - STOPPED_AT )) -gt 2400 ]; then
      st "FINAL: $(python -m eval.nightgen_manifest progress --manifest $ND/manifest.jsonl --state $ST)"
      scancel $NEXT 2>/dev/null; st "chain ended (successor $NEXT cancelled)"; exit 0
    fi
  fi
  if [ $(( $(date +%s) - LASTPROG )) -gt 900 ]; then
    LASTPROG=$(date +%s); st "progress: $(python -m eval.nightgen_manifest progress --manifest $ND/manifest.jsonl --state $ST) | in flight $(inflight) | queue $(squeue -h -u $USER -n ${PFX}_w0,${PFX}_w1,${PFX}_w2,${PFX}_w3,${PFX}_w4,${PFX}_w5 -o '%T' | sort | uniq -c | tr '\n' ' ')"
    Q=$(quota_pct); [ -n "$Q" ] && [ "$Q" -ge "$QUOTA_STOP_PCT" ] && { touch $ND/STOP; st "scratch at $Q %: STOP written"; }
    GB=$(python -m eval.nightgen_manifest progress --manifest $ND/manifest.jsonl --state $ST | sed -E 's/.* ([0-9.]+) GB kept.*/\1/')
    awk -v g="$GB" -v c="$CAP_GB" 'BEGIN{exit !(g>=c)}' && { touch $ND/STOP; st "kept data ${GB} GB >= cap $CAP_GB: STOP written"; }
  fi
  if [ $(( END - $(date +%s) )) -lt 0 ]; then st "wall time used; successor continues"; exit 0; fi
  sleep 60
done
