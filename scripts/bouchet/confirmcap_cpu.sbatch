#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --job-name=ccap_cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/confirmcap/logs/%x-%A_%a.out
# CONFIRM capture, CPU stages (docs/CONFIRM_CAPTURE.md; no GPU, no images shown).  env: CODE, STAGE, OUT (default $S/confirmcap), SRC ("manifest" default or "rows:<file>"), ARM (default T2)
#   STAGE=variants  lidar_v3b nominal + high variants of the T2 scans (raw frames kept by the render); symlinks to the generation chain's own stock variants (MAKE_STOCK_HIGH=1: make a missing stock
#                   high from the chain's raw frames); deletes the T2 raw frames once both T2 variants of a scene exist.  Array: --array=0-N shards scenes (SHARDS=N+1).
#   STAGE=qa        QA of both captures of every scene with a T2 scan (+ synth.qa_gate on the T2 scans, no sheets) -> $QADIR/<sid>.json (default $OUT/qa)
#                   optional env: IDTOL=<rel>:<abs> (identity checks accept float64 round-off, amendment B19: e.g. IDTOL=1e-12:1e-12; default bit for bit), QADIR (output dir of the records), SKIP_GATE=1 (do not re-run
#                   synth.qa_gate: reuse $OUT/qa_gate); the same IDTOL / QADIR / LISTDIR apply to STAGE=lists and STAGE=e2only (they refuse QA records made with another tolerance)
#   STAGE=lists     $OUT/lists/confirm_plates_both.txt + confirmcap_summary.json (deterministic function of the manifest and the QA JSONs)
#   STAGE=e2only    $OUT/lists/confirm_plates_e2only.{txt,json}: scenes whose stock capture passes and whose T2 capture fails ONLY synth.qa_gate E2_near_plane, with the offending frames and their minimum depth (numbers only;
#                   run after the last `lists`; the sensitivity list of the planner's decision of 2026-12-03 23:45 CST, a pure function of the QA JSONs + the depth minima of those T2 scans)
#   STAGE=qacompare compare $OUT/qa (production, bit for bit) with $QADIR (tolerant re-run): only the identity verdicts may differ -> $LISTDIR/qa_compare.json (numbers and scene ids only)
#   STAGE=joincheck metadata join of the scorer replayed on the listed scenes (gt.json asset ids vs the summary's meshes; fields of the sensitivity rows) -> $LISTDIR/meta_join_check.json (ids and counts only)
#   STAGE=dry       CPU replay check of every scene of the source (manifest: the accepted plate CONFIRM scenes; or rows): the sampler is replayed with the stock arguments and every equality check of
#                   synth.lowring_batch runs (`synth.batch --settle-only`, nothing rendered) -> $OUT/dry/summary_<shard>.tsv (sid, ok / FAIL + reason); shard it with --array=0-N and SHARDS=N+1.  Run it before the GPU array: a scene whose replay diverges would waste a render.
#   STAGE=valvariants / validate   (VALIDATION on NON-sealed scenes only, SRC=rows:<file>): variants of the validation scenes (stock and T2 from the raw frames), then the validation record
#                   $OUT/validation.json (T0 reproduction, T2 QA, comparison with an existing T2 root REF_T2, variant checks) and contact sheets of the non-sealed scenes (pictures: never for CONFIRM)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; STAGE=${STAGE:?}; OUT=${OUT:-$S/confirmcap}; SRC=${SRC:-manifest}; ARM=${ARM:-T2}; MANIFEST=${MANIFEST:-$S/nightgen2/manifest.jsonl}
case "$SRC" in rows:*) SRCARGS="--rows ${SRC#rows:}";; *) SRCARGS="--manifest $MANIFEST";; esac
GEN=${GEN:-$S/nightgen2/gen}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
QADIR=${QADIR:-$OUT/qa}; LISTDIR=${LISTDIR:-$OUT/lists}; IDARGS=""
[ -n "${IDTOL:-}" ] && IDARGS="--identity-tol-rel ${IDTOL%%:*} --identity-tol-abs ${IDTOL##*:}"
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline; mkdir -p $OUT/lists $OUT/qa $OUT/var $OUT/logs $QADIR $LISTDIR
echo "code $(cat $CODE/COMMIT) stage $STAGE out $OUT src $SRC $(date -Is)"
list_t2() { for d in $OUT/$ARM/scans/s9*; do [ -f $d/gt.json ] && basename $d; done; }
case "$STAGE" in
  variants)
    N=${SHARDS:-1}; K=${SLURM_ARRAY_TASK_ID:-0}
    list_t2 > $OUT/lists/t2_scans_$K.txt
    # stock variants: the generation chain makes v3b_nom (all accepted scenes) and v3b_high (accepted plate CONFIRM scenes) itself: link them (read-only on its tree).  MAKE_STOCK_HIGH=1 makes a missing
    # stock v3b_high from the chain's kept raw frames instead (same code, same seed 0: identical to what the chain would write).
    python -m eval.confirmcap variants --gen $GEN --label stock --scenes $OUT/lists/t2_scans_$K.txt --out $OUT/var --variants v3b_nom,v3b_high --shard $K/$N --link-stock
    python -m eval.confirmcap variants --gen $OUT/$ARM --label $ARM --scenes $OUT/lists/t2_scans_$K.txt --out $OUT/var --variants v3b_nom,v3b_high --shard $K/$N --delete-raw; rc=$?
    if [ "${MAKE_STOCK_HIGH:-0}" = 1 ]; then
      python -m eval.confirmcap variants --gen $GEN --label stock --scenes $OUT/lists/t2_scans_$K.txt --out $OUT/var --variants v3b_nom,v3b_high --shard $K/$N || rc=$((rc | 2))
    fi
    exit $rc;;
  qa)
    if [ -z "${SKIP_GATE:-}" ]; then
      list_t2 > $OUT/lists/t2_scans.txt
      python -m synth.qa_gate $(for s in $(cat $OUT/lists/t2_scans.txt); do echo $OUT/$ARM/scans/$s; done) --out $OUT/qa_gate --assets $S/poolwide/v2/pool_v2_index.jsonl --workers 4 > $OUT/logs/qa_gate.log 2>&1
      tail -n 3 $OUT/logs/qa_gate.log
    fi
    python -m eval.confirmcap qa $SRCARGS --out $OUT --arm $ARM --qa-dir $QADIR --gate-dir $OUT/qa_gate --workers 4 $IDARGS;;
  lists)
    python -m eval.confirmcap lists --manifest $MANIFEST --out $OUT --qa-dir $QADIR --var $OUT/var --dest $LISTDIR --arm $ARM --ng2-list $S/nightgen2/lists/confirm_plate_accepted.txt --pool-index $S/poolwide/v2/pool_v2_index.jsonl --families $S/nightgen2/plan/families.json $IDARGS;;
  e2only)
    python -m eval.confirmcap e2only --manifest $MANIFEST --out $OUT --qa-dir $QADIR --gate-dir $OUT/qa_gate --dest $LISTDIR --arm $ARM $IDARGS;;
  qacompare)
    python -m tools.confirmcap_qa_compare --old $OUT/qa --new $QADIR --out $LISTDIR/qa_compare.json;;
  joincheck)
    python -m tools.confirmcap_meta_join_check --ids $LISTDIR/confirm_plates_both.txt --summary $LISTDIR/confirmcap_summary.json --stock-root $GEN/scans --t2-root $OUT/$ARM/scans --out $LISTDIR/meta_join_check.json;;
  dry)
    source activate $P/envs/synth
    N=${SHARDS:-1}; K=${SLURM_ARRAY_TASK_ID:-0}
    ROWSF=$OUT/lists/dry_rows_$K.tsv; DRY=$OUT/dry; mkdir -p $DRY
    case "$SRC" in rows:*) grep -v '^#' ${SRC#rows:} > $ROWSF.all;; *) python -m eval.confirmcap rows --manifest $MANIFEST --out $ROWSF.all;; esac
    awk -v n=$N -v k=$K '(NR-1) % n == k' $ROWSF.all > $ROWSF
    : > $DRY/summary_$K.tsv
    while IFS= read -r ROW; do
      [ -z "$ROW" ] && continue; case "$ROW" in \#*) continue;; esac
      SID=$(printf '%s' "$ROW" | cut -f1)
      mapfile -d '' ARGS < <(python -m eval.confirmcap cmd --row "$ROW" --arm $ARM --out $DRY --code $CODE --settle-only)
      rm -rf $DRY/$ARM/specs/$SID $DRY/$ARM/failed/$SID.log
      timeout 40m python -m synth.batch "${ARGS[@]}" > $DRY/log_$SID.txt 2>&1
      if [ -f $DRY/$ARM/specs/$SID/spec.json ] && [ ! -f $DRY/$ARM/failed/$SID.log ]; then printf '%s\tok\n' $SID >> $DRY/summary_$K.tsv
      else printf '%s\tFAIL\t%s\n' $SID "$(grep -h -m1 -E 'Error|does not reproduce' $DRY/$ARM/failed/$SID.log 2>/dev/null | cut -c1-300)" >> $DRY/summary_$K.tsv; fi
    done < $ROWSF
    echo "dry run shard $K/$N: $(grep -c 'ok$' $DRY/summary_$K.tsv) ok, $(grep -c FAIL $DRY/summary_$K.tsv) FAIL of $(wc -l < $DRY/summary_$K.tsv)"
    exit 0;;
  valvariants)
    ROWS=${SRC#rows:}; rc=0
    while IFS=$'\t' read -r sid pool stock_root rest; do
      [ -z "$sid" ] && continue; case "$sid" in \#*) continue;; esac
      echo $sid > $OUT/lists/val_one.txt
      [ -f $OUT/$ARM/scans/$sid/gt.json ] || { echo "no $ARM scan for $sid"; continue; }
      python -m eval.confirmcap variants --gen $OUT/$ARM --label $ARM --scenes $OUT/lists/val_one.txt --out $OUT/var --variants v3b_nom,v3b_high --delete-raw || rc=1
      python -m eval.confirmcap variants --gen $stock_root --label stock --scenes $OUT/lists/val_one.txt --out $OUT/var --variants v3b_nom,v3b_high || rc=1
    done < $ROWS
    exit $rc;;
  validate)
    ROWS=${SRC#rows:}; REF_T2=${REF_T2:-$S/lowring/arms/T2}
    python -m eval.confirmcap validate --rows $ROWS --out $OUT --json $OUT/validation.json --ref-t2 $REF_T2 --var $OUT/var
    mkdir -p $OUT/sheets
    while IFS=$'\t' read -r sid pool stock_root rest; do
      [ -z "$sid" ] && continue; case "$sid" in \#*|s990*|s991*) continue;; esac     # pictures only for NON-sealed scenes
      for A in T0 T2; do [ -f $OUT/$A/scans/$sid/gt.json ] && python -m eval.lowring_qa --scan $OUT/$A/scans/$sid --stock $stock_root/scans/$sid --sheet $OUT/sheets/${A}_$sid.jpg --json $OUT/sheets/qa_${A}_$sid.json > /dev/null; done
    done < $ROWS;;
  *) echo "unknown STAGE $STAGE"; exit 2;;
esac
