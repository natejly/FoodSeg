#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --job-name=vcap_cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/valcap/logs/%x-%A_%a.out
# VAL capture, CPU stages (docs/VAL_CAPTURE.md; no GPU).  env: CODE, STAGE, OUT (default $S/valcap), MANIFEST (default $OUT/manifest_val.jsonl, the val-only snapshot), ARM (T2)
# The identity checks use the round-off tolerance of the sealed list (relative 1e-12, absolute 1e-12; amendment B19 of docs/CONFIRM_PREREG.md): IDTOL=1e-12:1e-12 by default; every other gate is the fixed gate of eval.confirmcap.
#   STAGE=manifest   write $OUT/manifest_val.jsonl = the rows of the nightgen2 manifest with set val (grep: no CONFIRM row is copied) + its sha256 (idempotent: kept if it exists)
#   STAGE=dry        CPU replay check of every val scene (synth.batch --settle-only: sampler replay + every equality check of lowring_batch, nothing rendered) -> $OUT/dry/summary_<shard>.tsv; SHARDS=N, --array=0-N-1
#   STAGE=variants   lidar_v3b nominal + high of the T2 scans (from the kept raw frames; then the T2 raw is deleted) and links to the chain's stock variants ($S/nightgen2/var, read-only); --array shards (SHARDS=N)
#   STAGE=qa         synth.qa_gate on the T2 scans (no sheets) + eval.valcap qa of both captures -> $OUT/qa/<sid>.json
#   STAGE=e2cause    eval.valcap e2cause -> $LISTDIR/e2_causes.{json,md}: what the low camera came close to (geometry; validation set only)
#   STAGE=e2report   tools.valcap_e2report -> $LISTDIR/e2_report.{json,md}: the E2 failures at the level of the table objects (kind, height, approach distance of the low camera path)
#   STAGE=lists      $LISTDIR/val_plates_both.txt, val_plates_strict.txt, valcap_summary.{json,md} (embeds e2_causes.json when it exists)
#   STAGE=e2only     $LISTDIR/val_plates_e2only.{txt,json}
#   STAGE=joincheck  metadata join of the scorer replayed on the listed scenes -> $LISTDIR/meta_join_check.json
#   STAGE=finalize   consistency checks of the final files; writes $LISTDIR/FINAL_OK (the controller's completion marker)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; STAGE=${STAGE:?}; OUT=${OUT:-$S/valcap}; ARM=${ARM:-T2}; MANIFEST=${MANIFEST:-$OUT/manifest_val.jsonl}
case "$OUT" in $S/valcap*) ;; *) echo "REFUSED: OUT must be under $S/valcap (got $OUT)"; exit 2;; esac
GEN=${GEN:-$S/nightgen2/gen}; QADIR=${QADIR:-$OUT/qa}; LISTDIR=${LISTDIR:-$OUT/lists}; IDTOL=${IDTOL:-1e-12:1e-12}
IDARGS="--identity-tol-rel ${IDTOL%%:*} --identity-tol-abs ${IDTOL##*:}"
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline; mkdir -p $OUT/lists $OUT/qa $OUT/var $OUT/logs $QADIR $LISTDIR
echo "code $(cat $CODE/COMMIT) stage $STAGE out $OUT manifest $MANIFEST $(date -Is)"
list_t2() { for d in $OUT/$ARM/scans/s99[23]*; do [ -f $d/gt.json ] && basename $d; done; }
case "$STAGE" in
  manifest)
    if [ ! -s $OUT/manifest_val.jsonl ]; then
      grep '"set": "val"' $S/nightgen2/manifest.jsonl > $OUT/manifest_val.jsonl.tmp && mv $OUT/manifest_val.jsonl.tmp $OUT/manifest_val.jsonl
    fi
    sha256sum $OUT/manifest_val.jsonl | tee $OUT/manifest_val.sha256; wc -l < $OUT/manifest_val.jsonl;;
  dry)
    source activate $P/envs/synth
    N=${SHARDS:-1}; K=${SLURM_ARRAY_TASK_ID:-0}
    ROWSF=$OUT/lists/dry_rows_$K.tsv; DRY=$OUT/dry; mkdir -p $DRY
    python -m eval.valcap rows --manifest $MANIFEST --out $ROWSF.all
    awk -v n=$N -v k=$K '(NR-1) % n == k' $ROWSF.all > $ROWSF
    : > $DRY/summary_$K.tsv
    while IFS= read -r ROW; do
      [ -z "$ROW" ] && continue
      SID=$(printf '%s' "$ROW" | cut -f1)
      mapfile -d '' ARGS < <(python -m eval.valcap cmd --row "$ROW" --arm $ARM --out $DRY --code $CODE --settle-only)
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
    python -m eval.valcap variants --gen $GEN --label stock --scenes $OUT/lists/t2_scans_$K.txt --out $OUT/var --variants v3b_nom,v3b_high --shard $K/$N --link-stock
    python -m eval.valcap variants --gen $OUT/$ARM --label $ARM --scenes $OUT/lists/t2_scans_$K.txt --out $OUT/var --variants v3b_nom,v3b_high --shard $K/$N --delete-raw; rc=$?
    exit $rc;;
  qa)
    list_t2 > $OUT/lists/t2_scans.txt
    python -m synth.qa_gate $(for s in $(cat $OUT/lists/t2_scans.txt); do echo $OUT/$ARM/scans/$s; done) --out $OUT/qa_gate --assets $S/poolwide/v2/pool_v2_index.jsonl --workers 4 > $OUT/logs/qa_gate.log 2>&1
    tail -n 3 $OUT/logs/qa_gate.log
    python -m eval.valcap qa --manifest $MANIFEST --out $OUT --arm $ARM --qa-dir $QADIR --gate-dir $OUT/qa_gate --workers 4 $IDARGS;;
  e2cause)
    python -m eval.valcap e2cause --manifest $MANIFEST --out $OUT --qa-dir $QADIR --gate-dir $OUT/qa_gate --dest $LISTDIR --arm $ARM --overlays $LISTDIR/e2_views $IDARGS;;
  e2report)
    python -m tools.valcap_e2report --manifest $MANIFEST --out $OUT --e2cause $LISTDIR/e2_causes.json --dest $LISTDIR --arm $ARM;;
  lists)
    EC=""; [ -f $LISTDIR/e2_causes.json ] && EC="--e2cause $LISTDIR/e2_causes.json"
    python -m eval.valcap lists --manifest $MANIFEST --out $OUT --qa-dir $QADIR --var $OUT/var --dest $LISTDIR --arm $ARM --ng2-list $S/nightgen2/lists/val_plate_accepted.txt --pool-index $S/poolwide/v2/pool_v2_index.jsonl --families $S/nightgen2/plan/families.json $EC $IDARGS;;
  e2only)
    python -m eval.valcap e2only --manifest $MANIFEST --out $OUT --qa-dir $QADIR --gate-dir $OUT/qa_gate --dest $LISTDIR --arm $ARM $IDARGS;;
  joincheck)
    python -m tools.confirmcap_meta_join_check --ids $LISTDIR/val_plates_both.txt --summary $LISTDIR/valcap_summary.json --stock-root $GEN/scans --t2-root $OUT/$ARM/scans --out $LISTDIR/meta_join_check.json;;
  finalize)
    python -m tools.valcap_finalize --out $OUT --lists $LISTDIR --manifest $MANIFEST --arm $ARM;;
  *) echo "unknown STAGE $STAGE"; exit 2;;
esac
