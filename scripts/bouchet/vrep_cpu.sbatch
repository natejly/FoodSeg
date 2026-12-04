#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --job-name=vrep_cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/valrep/logs/%x-%A_%a.out
# VAL repeat captures, CPU stages (docs/VAL_REPEAT.md; no GPU).  env: CODE, STAGE, OUT (default $S/valrep), MANIFEST ($S/valcap/manifest_val.jsonl, read-only), IDS ($S/valcap/lists/val_plates_both.txt), LISTDIR ($OUT/lists)
# The identity tolerance of every QA record is the round-off tolerance of the sealed list (relative 1e-12, absolute 1e-12; docs/CONFIRM_PREREG.md amendment B19): IDTOL=1e-12:1e-12.
#   STAGE=dry        CPU replay of every (scene, repeat) (`eval.valrep batch --settle-only`: the sampler replay, every equality check of the generator, the composed spec; nothing rendered) -> $OUT/dry/{rep2,rep3}/specs, summary_<shard>.tsv
#                    (ok / FAIL + the camera-gate numbers of the composed spec); SHARDS=N, --array=0-N-1
#   STAGE=drycheck  eval.valrep drycheck: the camera-path gates of the composed specs of the dry run -> $OUT/dry/drycheck.json
#   STAGE=qagate     synth.qa_gate (no sheets) on the repeat scans of shard K/N -> $OUT/qa_gate/repK/<sid>.json      (SHARDS=N, --array=0-N-1)
#   STAGE=validate   (validation of section 2; one scene per array task of VSIDS="s992200 s993200", repeats VREPS="2 3") tools.valrep_compare control (the repeat's kept raw frames finalized twice more) + analyze -> $OUT/valcheck, $OUT/valdir
#   STAGE=valreport  tools.valrep_compare report -> $OUT/valdir/report/validation.{json,md}
#   STAGE=qa         eval.valrep qa of every repeat scan (or dead marker) -> $OUT/qa/repK/<sid>.json
#   STAGE=lists      lists + summary + failure table + E2-only frame lists -> $LISTDIR
#   STAGE=e2cause    eval.valrep e2cause: what the camera of each repeat that fails E2_near_plane came close to -> $LISTDIR/val_plates_rep_e2_causes.{json,md}
#   STAGE=readiness  eval.valrep readiness: the frozen runner's layout / truth checks on the repeat scans -> $LISTDIR/readiness.json
#   STAGE=finalize   consistency checks of the final files; writes $LISTDIR/FINAL_OK (the controller's completion marker)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; STAGE=${STAGE:?}; OUT=${OUT:-$S/valrep}; MANIFEST=${MANIFEST:-$S/valcap/manifest_val.jsonl}; IDS=${IDS:-$S/valcap/lists/val_plates_both.txt}
case "$OUT" in $S/valrep*) ;; *) echo "REFUSED: OUT must be under $S/valrep (got $OUT)"; exit 2;; esac
QADIR=${QADIR:-$OUT/qa}; LISTDIR=${LISTDIR:-$OUT/lists}; GATEDIR=${GATEDIR:-$OUT/qa_gate}; IDTOL=${IDTOL:-1e-12:1e-12}
IDARGS="--identity-tol-rel ${IDTOL%%:*} --identity-tol-abs ${IDTOL##*:}"
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline; mkdir -p $OUT/lists $OUT/qa $OUT/logs $QADIR $LISTDIR $GATEDIR
echo "code $(cat $CODE/COMMIT) stage $STAGE out $OUT manifest $MANIFEST ids $IDS $(date -Is)"
shard_ids() { awk -v n=${SHARDS:-1} -v k=${SLURM_ARRAY_TASK_ID:-0} '(NR-1) % n == k' $IDS; }
case "$STAGE" in
  dry)
    source activate $P/envs/synth
    export PYTHONPATH=$CODE/pipeline
    N=${SHARDS:-1}; K=${SLURM_ARRAY_TASK_ID:-0}
    ROWSF=$OUT/lists/dry_rows_$K.tsv; DRY=${DRY:-$OUT/dry}; mkdir -p $DRY
    python -m eval.valrep rows --manifest $MANIFEST --ids $IDS --out $ROWSF.all
    awk -v n=$N -v k=$K '(NR-1) % n == k' $ROWSF.all > $ROWSF
    : > $DRY/summary_$K.tsv
    while IFS= read -r ROW; do
      [ -z "$ROW" ] && continue
      SID=$(printf '%s' "$ROW" | cut -f1)
      for REP in 2 3; do
        mapfile -d '' ARGS < <(python -m eval.valrep cmd --row "$ROW" --arm rep$REP --out $DRY --code $CODE --settle-only)
        rm -rf $DRY/rep$REP/specs/$SID $DRY/rep$REP/failed/$SID.log
        timeout 40m python -m eval.valrep batch --rep $REP -- "${ARGS[@]}" > $DRY/log_rep${REP}_$SID.txt 2>&1
        if [ -f $DRY/rep$REP/specs/$SID/spec.json ] && [ ! -f $DRY/rep$REP/failed/$SID.log ]; then printf '%s\t%s\tok\n' $SID rep$REP >> $DRY/summary_$K.tsv
        else printf '%s\t%s\tFAIL\t%s\n' $SID rep$REP "$(grep -h -m1 -E 'Error|does not reproduce|REFUSED' $DRY/rep$REP/failed/$SID.log $DRY/log_rep${REP}_$SID.txt 2>/dev/null | head -1 | cut -c1-300)" >> $DRY/summary_$K.tsv; fi
      done
    done < $ROWSF
    echo "dry run shard $K/$N: $(grep -c 'ok$' $DRY/summary_$K.tsv) ok, $(grep -c FAIL $DRY/summary_$K.tsv) FAIL of $(wc -l < $DRY/summary_$K.tsv)"
    exit 0;;
  drycheck)
    python -m eval.valrep drycheck --manifest $MANIFEST --ids $IDS --dry ${DRY:-$OUT/dry} --dest ${DRY:-$OUT/dry};;
  qagate)
    for REP in 2 3; do
      shard_ids | while read s; do [ -f $OUT/rep$REP/scans/$s/gt.json ] && echo $OUT/rep$REP/scans/$s; done > $OUT/lists/gate_rep${REP}_${SLURM_ARRAY_TASK_ID:-0}.txt
      if [ -s $OUT/lists/gate_rep${REP}_${SLURM_ARRAY_TASK_ID:-0}.txt ]; then
        python -m synth.qa_gate $(cat $OUT/lists/gate_rep${REP}_${SLURM_ARRAY_TASK_ID:-0}.txt) --out $GATEDIR/rep$REP --assets $S/poolwide/v2/pool_v2_index.jsonl --workers 4 > $OUT/logs/qa_gate_rep${REP}_${SLURM_ARRAY_TASK_ID:-0}.log 2>&1
        tail -n 2 $OUT/logs/qa_gate_rep${REP}_${SLURM_ARRAY_TASK_ID:-0}.log
      fi
    done
    exit 0;;
  validate)
    VSIDS=${VSIDS:-"s992200 s993200"}; set -- $VSIDS; K=${SLURM_ARRAY_TASK_ID:-0}; SID=${@:$((K+1)):1}
    [ -n "$SID" ] || { echo "no scene for task $K"; exit 0; }
    VREPS=${VREPS:-"2 3"}; RA=""; for r in $VREPS; do RA="$RA --rep $r"; done
    python -m tools.valrep_compare control --root $OUT --sid $SID --rep 2 --out $OUT/valcheck && \
    python -m tools.valrep_compare analyze --root $OUT --sid $SID $RA --check $OUT/valcheck --out $OUT/valdir;;
  valreport)
    python -m tools.valrep_compare report --dir $OUT/valdir --out $OUT/valdir/report;;
  qa)
    python -m eval.valrep qa --manifest $MANIFEST --ids $IDS --out $OUT --qa-dir $QADIR --gate-dir $GATEDIR --workers ${QA_WORKERS:-4} $IDARGS;;
  lists)
    python -m eval.valrep lists --manifest $MANIFEST --ids $IDS --out $OUT --qa-dir $QADIR --gate-dir $GATEDIR --dest $LISTDIR $IDARGS;;
  e2cause)
    python -m eval.valrep e2cause --manifest $MANIFEST --ids $IDS --out $OUT --qa-dir $QADIR --dest $LISTDIR;;
  readiness)
    python -m eval.valrep readiness --manifest $MANIFEST --ids $IDS --out $OUT --dest $LISTDIR;;
  finalize)
    python -m tools.valrep_finalize --out $OUT --lists $LISTDIR --manifest $MANIFEST --ids $IDS;;
  *) echo "unknown STAGE $STAGE"; exit 2;;
esac
