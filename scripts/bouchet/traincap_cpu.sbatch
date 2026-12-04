#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --job-name=tcap_cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/traincap/logs/%x-%A_%a.out
# TRAIN capture, CPU stages (docs/TRAIN_DEV.md section 3; no GPU; model: valcap_cpu.sbatch).  env: CODE, STAGE, OUT (default $S/traincap), MANIFEST (default $OUT/manifest_train.jsonl, the train-only snapshot), ARM (T2)
# The identity checks use the round-off tolerance of the sealed list (relative 1e-12, absolute 1e-12; amendment B19 of docs/CONFIRM_PREREG.md): IDTOL=1e-12:1e-12 by default; every other gate is the fixed gate of eval.confirmcap.
#   STAGE=snapshot   refresh $MANIFEST = the train rows of the live nightgen2 manifest (eval.traincap snapshot: atomic, complete lines only, no CONFIRM / val row parsed)
#   STAGE=dry        CPU replay check of the accepted train scenes (SIDS="s994252 ..." or all; synth.batch --settle-only: sampler replay + every equality check of lowring_batch, nothing rendered) -> $OUT/dry/summary_<shard>.tsv
#   STAGE=variants   lidar_v3b nominal + high of the stock scans (links what the chain made, builds the rest from the kept STOCK raw frames; the nightgen2 raw frames are never deleted) and of the T2 scans (from the kept T2 raw
#                    frames; DELETE_T2_RAW=1 removes them afterwards, default: kept); --array shards (SHARDS=N)
#   STAGE=qa         INCREMENTAL: synth.qa_gate + eval.traincap qa only for scenes without a QA record (or whose T2 scan / dead marker is newer) -> $OUT/qa/<sid>.json
#   STAGE=e2cause    eval.traincap e2cause -> $LISTDIR/e2_causes.{json,md}: what the low camera came close to (geometry; train set, not sealed)
#   STAGE=e2report   eval.traincap e2report -> $LISTDIR/e2_report.{json,md}: the E2 failures at the level of the table objects
#   STAGE=lists      $LISTDIR/train_plates_both.txt, train_plates_strict.txt, traincap_summary.{json,md} (embeds e2_causes.json when it exists)
#   STAGE=e2only     $LISTDIR/train_plates_e2only.{txt,json}
#   STAGE=joincheck  metadata join of the scorer replayed on the listed scenes -> $LISTDIR/meta_join_check.json
#   STAGE=finalize   consistency checks of the final files; writes $LISTDIR/FINAL_OK (the controller's completion marker)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; STAGE=${STAGE:?}; OUT=${OUT:-$S/traincap}; ARM=${ARM:-T2}; MANIFEST=${MANIFEST:-$OUT/manifest_train.jsonl}; LIVE=${LIVE_MANIFEST:-$S/nightgen2/manifest.jsonl}
case "$OUT" in $S/traincap*) ;; *) echo "REFUSED: OUT must be under $S/traincap (got $OUT)"; exit 2;; esac
GEN=${GEN:-$S/nightgen2/gen}; QADIR=${QADIR:-$OUT/qa}; LISTDIR=${LISTDIR:-$OUT/lists}; IDTOL=${IDTOL:-1e-12:1e-12}; DELETE_T2_RAW=${DELETE_T2_RAW:-0}
IDARGS="--identity-tol-rel ${IDTOL%%:*} --identity-tol-abs ${IDTOL##*:}"
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline; mkdir -p $OUT/lists $OUT/qa $OUT/var $OUT/logs $QADIR $LISTDIR
echo "code $(cat $CODE/COMMIT) stage $STAGE out $OUT manifest $MANIFEST $(date -Is)"
list_t2() { for d in $OUT/$ARM/scans/s99[45]*; do [ -f $d/gt.json ] && basename $d; done; }
case "$STAGE" in
  snapshot)
    python -m eval.traincap snapshot --src $LIVE --dst $MANIFEST;;
  dry)
    source activate $P/envs/synth
    N=${SHARDS:-1}; K=${SLURM_ARRAY_TASK_ID:-0}
    python -m eval.traincap snapshot --src $LIVE --dst $MANIFEST > /dev/null
    ROWSF=$OUT/lists/dry_rows_$K.tsv; DRY=$OUT/dry; mkdir -p $DRY
    python -m eval.traincap rows --manifest $MANIFEST --out $ROWSF.all
    if [ -n "${SIDS:-}" ]; then for s in $SIDS; do awk -F'\t' -v s=$s '$1==s' $ROWSF.all; done > $ROWSF.sel; mv $ROWSF.sel $ROWSF.all; fi
    awk -v n=$N -v k=$K '(NR-1) % n == k' $ROWSF.all > $ROWSF
    : > $DRY/summary_$K.tsv
    while IFS= read -r ROW; do
      [ -z "$ROW" ] && continue
      SID=$(printf '%s' "$ROW" | cut -f1)
      mapfile -d '' ARGS < <(python -m eval.traincap cmd --row "$ROW" --arm $ARM --out $DRY --code $CODE --settle-only)
      rm -rf $DRY/$ARM/specs/$SID $DRY/$ARM/failed/$SID.log
      timeout 40m python -m synth.batch "${ARGS[@]}" > $DRY/log_$SID.txt 2>&1
      if [ -f $DRY/$ARM/specs/$SID/spec.json ] && [ ! -f $DRY/$ARM/failed/$SID.log ]; then printf '%s\tok\n' $SID >> $DRY/summary_$K.tsv
      else printf '%s\tFAIL\t%s\n' $SID "$(grep -h -m1 -E 'Error|does not reproduce' $DRY/$ARM/failed/$SID.log 2>/dev/null | cut -c1-300)" >> $DRY/summary_$K.tsv; fi
    done < $ROWSF
    echo "dry run shard $K/$N: $(grep -c 'ok$' $DRY/summary_$K.tsv) ok, $(grep -c FAIL $DRY/summary_$K.tsv) FAIL of $(wc -l < $DRY/summary_$K.tsv)"
    exit 0;;
  variants)
    N=${SHARDS:-1}; K=${SLURM_ARRAY_TASK_ID:-0}
    list_t2 > $OUT/lists/t2_scans_$K.txt
    DELARG=""; [ "$DELETE_T2_RAW" = 1 ] && DELARG="--delete-raw"
    # stock: link what the generation chain made (nominal), then build the rest (v3b_high; v3b_nom if the chain skipped it) from the kept stock raw frames into $OUT/var; never --delete-raw here
    python -m eval.traincap variants --gen $GEN --label stock --scenes $OUT/lists/t2_scans_$K.txt --out $OUT/var --variants v3b_nom,v3b_high --shard $K/$N --link-stock
    python -m eval.traincap variants --gen $GEN --label stock --scenes $OUT/lists/t2_scans_$K.txt --out $OUT/var --variants v3b_nom,v3b_high --shard $K/$N; rc1=$?
    python -m eval.traincap variants --gen $OUT/$ARM --label $ARM --scenes $OUT/lists/t2_scans_$K.txt --out $OUT/var --variants v3b_nom,v3b_high --shard $K/$N $DELARG; rc2=$?
    [ $rc1 -eq 0 ] && [ $rc2 -eq 0 ]; exit $?;;
  qa)
    python -m eval.traincap snapshot --src $LIVE --dst $MANIFEST > /dev/null
    : > $OUT/lists/qa_new.txt; : > $OUT/lists/qa_new_scans.txt
    for s in $(list_t2); do
      if [ ! -f $QADIR/$s.json ] || [ $OUT/$ARM/scans/$s/gt.json -nt $QADIR/$s.json ]; then echo $s >> $OUT/lists/qa_new.txt; echo $s >> $OUT/lists/qa_new_scans.txt; fi
    done
    for f in $OUT/state/dead/${ARM}_s99[45]*.json; do
      [ -f "$f" ] || continue; s=$(basename $f .json); s=${s#${ARM}_}
      if [ ! -f $QADIR/$s.json ] || [ $f -nt $QADIR/$s.json ]; then echo $s >> $OUT/lists/qa_new.txt; fi
    done
    echo "scenes needing QA: $(wc -l < $OUT/lists/qa_new.txt) (with a T2 scan: $(wc -l < $OUT/lists/qa_new_scans.txt))"
    [ -s $OUT/lists/qa_new.txt ] || exit 0
    if [ -s $OUT/lists/qa_new_scans.txt ]; then
      python -m synth.qa_gate $(for s in $(cat $OUT/lists/qa_new_scans.txt); do echo $OUT/$ARM/scans/$s; done) --out $OUT/qa_gate --assets $S/poolwide/v2/pool_v2_index.jsonl --workers 4 >> $OUT/logs/qa_gate.log 2>&1
      tail -n 3 $OUT/logs/qa_gate.log
    fi
    python -m eval.traincap qa --manifest $MANIFEST --out $OUT --arm $ARM --qa-dir $QADIR --gate-dir $OUT/qa_gate --workers 4 $IDARGS $(for s in $(cat $OUT/lists/qa_new.txt); do echo --sid $s; done);;
  e2cause)
    python -m eval.traincap e2cause --manifest $MANIFEST --out $OUT --qa-dir $QADIR --gate-dir $OUT/qa_gate --dest $LISTDIR --arm $ARM --overlays $LISTDIR/e2_views $IDARGS;;
  e2report)
    python -m eval.traincap e2report --manifest $MANIFEST --out $OUT --e2cause $LISTDIR/e2_causes.json --dest $LISTDIR --arm $ARM;;
  lists)
    python -m eval.traincap snapshot --src $LIVE --dst $MANIFEST > /dev/null
    EC=""; [ -f $LISTDIR/e2_causes.json ] && EC="--e2cause $LISTDIR/e2_causes.json"
    python -m eval.traincap lists --manifest $MANIFEST --out $OUT --qa-dir $QADIR --var $OUT/var --dest $LISTDIR --arm $ARM --ng2-list $S/nightgen2/lists/train_plate_accepted.txt --pool-index $S/poolwide/v2/pool_v2_index.jsonl --families $S/nightgen2/plan/families.json $EC $IDARGS;;
  e2only)
    python -m eval.traincap e2only --manifest $MANIFEST --out $OUT --qa-dir $QADIR --gate-dir $OUT/qa_gate --dest $LISTDIR --arm $ARM $IDARGS;;
  joincheck)
    python -m tools.confirmcap_meta_join_check --ids $LISTDIR/train_plates_both.txt --summary $LISTDIR/traincap_summary.json --stock-root $GEN/scans --t2-root $OUT/$ARM/scans --out $LISTDIR/meta_join_check.json;;
  finalize)
    python -m tools.traincap_finalize --out $OUT --lists $LISTDIR --manifest $MANIFEST --live $LIVE --families $S/nightgen2/plan/families.json --arm $ARM;;
  *) echo "unknown STAGE $STAGE"; exit 2;;
esac
