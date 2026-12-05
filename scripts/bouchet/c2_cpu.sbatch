#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --job-name=c2_cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/%x-%A_%a.out
# CONFIRM-2 capture, CPU stages (docs/CONFIRM2_CAPTURE.md; no GPU; model: traincap_cpu.sbatch + vrep_cpu.sbatch).  env: CODE, STAGE, OUT (default $S/seal2), ND ($OUT/ng), PLAN ($S/seal2/plan), MANIFEST ($OUT/manifest_c2.jsonl)
# The identity checks use the round-off tolerance of the sealed list (relative 1e-12, absolute 1e-12; amendment B19 of docs/CONFIRM_PREREG.md): IDTOL=1e-12:1e-12 by default; every other gate is the fixed gate of eval.confirmcap / eval.valrep.
# THE SET IS SEALED: no stage shows an image or runs a method on a scan (synth.qa_gate runs without --sheet).
#   STAGE=snapshot   refresh $MANIFEST from the live generation manifest (eval.seal2cap snapshot)
#   STAGE=dry        CPU replay (settle-only: the sampler replay, every equality check of the generator, the composed spec; nothing rendered) of the three captures of the scenes in SIDS (or all accepted) -> $OUT/dry/summary_<shard>.tsv; SHARDS=N, --array
#   STAGE=drycheck   eval.seal2cap drycheck: the camera-path gates of the composed specs of the dry run -> $OUT/dry/drycheck.json
#   STAGE=variants   lidar_v3b nominal + high of the stock scans (links what the chain made, builds missing ones from the stock raw frames), capture 1 (seed 0) and the repeats (device held, fresh noise); --array shards (SHARDS=N)
#   STAGE=qa         INCREMENTAL: synth.qa_gate + eval.seal2cap qa for every capture without a QA record (or whose scan / dead marker is newer); a repeat is judged only once capture 1 is resolved (scan or dead marker)
#   STAGE=lists      $LISTDIR: the lists, confirm2cap_summary.{json,md}, confirm2_failures.tsv, confirm2_plan_order.tsv
#   STAGE=e2only     $LISTDIR/confirm2_e2only_{T2,rep2,rep3}.{txt,json}
#   STAGE=readiness  the frozen runner's layout / truth checks on the scans of the all-four scenes -> $LISTDIR/readiness.json
#   STAGE=joincheck  the scorer's metadata join replayed on the all4 scenes for capture 1 and both repeats -> $LISTDIR/meta_join_check_{T2,rep2,rep3}.json
#   STAGE=finalize   consistency checks of the final files; writes $LISTDIR/FINAL_OK (the controller's completion marker)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; STAGE=${STAGE:?}; OUT=${OUT:-$S/seal2}; ND=${ND:-$OUT/ng}; PLAN=${PLAN:-$S/seal2/plan}; MANIFEST=${MANIFEST:-$OUT/manifest_c2.jsonl}; LIVE=${LIVE_MANIFEST:-$ND/manifest.jsonl}
case "$OUT" in $S/seal2|$S/seal2/*) ;; *) echo "REFUSED: OUT must be under $S/seal2 (got $OUT)"; exit 2;; esac
GEN=${GEN:-$ND/gen}; QUEUE=${QUEUE:-$PLAN/queue.jsonl}; LISTDIR=${LISTDIR:-$OUT/lists}; GATEDIR=${GATEDIR:-$OUT/qa_gate}; IDTOL=${IDTOL:-1e-12:1e-12}
IDARGS="--identity-tol-rel ${IDTOL%%:*} --identity-tol-abs ${IDTOL##*:}"
export C2_OUT=$OUT C2_ND=$ND C2_PLAN=$PLAN
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline; mkdir -p $OUT/lists $OUT/qa $OUT/qa_rep $OUT/var $OUT/logs $LISTDIR $GATEDIR
echo "code $(cat $CODE/COMMIT) stage $STAGE out $OUT manifest $MANIFEST $(date -Is)"
list_scans() { for d in $OUT/$1/scans/s99[67][0-9][0-9][0-9]; do [ -f $d/gt.json ] && basename $d; done; }        # scenes with a finished scan of capture $1 (exact six-digit ids: a leftover <sid>.tmp directory is not a scan)
list_dead() { for f in $OUT/state/dead/$1_s99[67][0-9][0-9][0-9].json; do [ -f "$f" ] || continue; b=$(basename $f .json); echo ${b#$1_}; done; }
snap() { python -m eval.seal2cap snapshot --src $LIVE --dst $MANIFEST > /dev/null; }
case "$STAGE" in
  snapshot)
    python -m eval.seal2cap snapshot --src $LIVE --dst $MANIFEST;;
  dry)
    source activate $P/envs/synth
    export PYTHONPATH=$CODE/pipeline
    N=${SHARDS:-1}; K=${SLURM_ARRAY_TASK_ID:-0}
    snap
    ROWSF=$OUT/lists/dry_rows_$K.tsv; DRY=${DRY:-$OUT/dry}; mkdir -p $DRY
    python -m eval.seal2cap rows --manifest $MANIFEST --queue $QUEUE --out-file $ROWSF.all
    if [ -n "${SIDS:-}" ]; then for s in $SIDS; do awk -F'\t' -v s=$s '$1==s' $ROWSF.all; done > $ROWSF.sel; mv $ROWSF.sel $ROWSF.all; fi
    awk -v n=$N -v k=$K '(NR-1) % n == k' $ROWSF.all > $ROWSF
    : > $DRY/summary_$K.tsv
    while IFS= read -r ROW; do
      [ -z "$ROW" ] && continue
      SID=$(printf '%s' "$ROW" | cut -f1)
      for ARM in T2 rep2 rep3; do
        mapfile -d '' ARGS < <(python -m eval.seal2cap cmd --row "$ROW" --arm $ARM --out $DRY --code $CODE --settle-only)
        rm -rf $DRY/$ARM/specs/$SID $DRY/$ARM/failed/$SID.log
        if [ $ARM = T2 ]; then timeout 40m python -m synth.batch "${ARGS[@]}" > $DRY/log_${ARM}_$SID.txt 2>&1
        else timeout 40m python -m eval.seal2cap batch --rep ${ARM#rep} -- "${ARGS[@]}" > $DRY/log_${ARM}_$SID.txt 2>&1; fi
        if [ -f $DRY/$ARM/specs/$SID/spec.json ] && [ ! -f $DRY/$ARM/failed/$SID.log ]; then printf '%s\t%s\tok\n' $SID $ARM >> $DRY/summary_$K.tsv
        else printf '%s\t%s\tFAIL\t%s\n' $SID $ARM "$(grep -h -m1 -E 'Error|does not reproduce|REFUSED' $DRY/$ARM/failed/$SID.log $DRY/log_${ARM}_$SID.txt 2>/dev/null | head -1 | cut -c1-300)" >> $DRY/summary_$K.tsv; fi
      done
    done < $ROWSF
    echo "dry run shard $K/$N: $(grep -c 'ok$' $DRY/summary_$K.tsv) ok, $(grep -c FAIL $DRY/summary_$K.tsv) FAIL of $(wc -l < $DRY/summary_$K.tsv)"
    exit 0;;
  drycheck)
    python -m eval.seal2cap drycheck --manifest $MANIFEST --queue $QUEUE --dry ${DRY:-$OUT/dry} --dest ${DRY:-$OUT/dry};;
  variants)
    N=${SHARDS:-1}; K=${SLURM_ARRAY_TASK_ID:-0}
    for a in T2 rep2 rep3; do list_scans $a; done | sort -u | awk -v n=$N -v k=$K '(NR-1) % n == k' > $OUT/lists/var_scenes_$K.txt
    rc=0
    # stock: link what the generation chain made (nominal + high), build the rest from the kept stock raw frames; never --delete-raw
    python -m eval.seal2cap variants --out $OUT --nd $ND --label stock --scenes $OUT/lists/var_scenes_$K.txt --variants v3b_nom,v3b_high --link-stock
    python -m eval.seal2cap variants --out $OUT --nd $ND --label stock --scenes $OUT/lists/var_scenes_$K.txt --variants v3b_nom,v3b_high || rc=1
    for a in T2 rep2 rep3; do
      list_scans $a | sort | awk -v n=$N -v k=$K '(NR-1) % n == k' > $OUT/lists/var_${a}_$K.txt
      python -m eval.seal2cap variants --out $OUT --nd $ND --label $a --scenes $OUT/lists/var_${a}_$K.txt --variants v3b_nom,v3b_high || rc=1
    done
    exit $rc;;
  qa)
    snap
    # which captures need (re)QA: a QA record missing or older than the scan / dead marker; a repeat only once capture 1 is resolved (scan or dead marker)
    list_scans T2 | sort > $OUT/lists/t2_scans.txt; list_dead T2 | sort > $OUT/lists/t2_dead.txt; sort -u $OUT/lists/t2_scans.txt $OUT/lists/t2_dead.txt > $OUT/lists/t2_resolved.txt
    : > $OUT/lists/qa_gate_scans.txt
    needs() {   # $1 arm, prints scene ids needing QA
      local a=$1 s ref f
      for s in $( { list_scans $a; list_dead $a; } | sort -u ); do
        [ $a = T2 ] || grep -qx $s $OUT/lists/t2_resolved.txt || continue
        f=$OUT/qa/$s.json; [ $a = T2 ] || f=$OUT/qa_rep/$a/$s.json
        if [ ! -f $f ]; then echo $s; continue; fi
        for ref in $OUT/$a/scans/$s/gt.json $OUT/state/dead/${a}_$s.json $( [ $a = T2 ] || echo $OUT/T2/scans/$s/gt.json $OUT/state/dead/T2_$s.json ); do [ -f $ref ] && [ $ref -nt $f ] && { echo $s; break; }; done
      done
    }
    for a in T2 rep2 rep3; do needs $a > $OUT/lists/qa_new_$a.txt; done
    echo "captures needing QA: T2 $(wc -l < $OUT/lists/qa_new_T2.txt), rep2 $(wc -l < $OUT/lists/qa_new_rep2.txt), rep3 $(wc -l < $OUT/lists/qa_new_rep3.txt)"
    for a in T2 rep2 rep3; do
      GD=$GATEDIR; [ $a = T2 ] || GD=$GATEDIR/$a
      for s in $(cat $OUT/lists/qa_new_$a.txt); do [ -f $OUT/$a/scans/$s/gt.json ] && echo $OUT/$a/scans/$s; done > $OUT/lists/qa_gate_$a.txt
      if [ -s $OUT/lists/qa_gate_$a.txt ]; then
        python -m synth.qa_gate $(cat $OUT/lists/qa_gate_$a.txt) --out $GD --assets $S/poolwide/v2/pool_v2_index.jsonl --workers 4 >> $OUT/logs/qa_gate_$a.log 2>&1; tail -n 2 $OUT/logs/qa_gate_$a.log
      fi
      if [ -s $OUT/lists/qa_new_$a.txt ]; then
        python -m eval.seal2cap qa --manifest $MANIFEST --out $OUT --queue $QUEUE --arms $a --gate-dir $GATEDIR --workers 4 $IDARGS $(for s in $(cat $OUT/lists/qa_new_$a.txt); do echo --sid $s; done)
      fi
    done;;
  lists)
    snap
    python -m eval.seal2cap lists --manifest $MANIFEST --out $OUT --queue $QUEUE --dest $LISTDIR --var $OUT/var --ng2-list $ND/lists/confirm_plate_accepted.txt --pool-index $S/poolwide/v2/pool_v2_index.jsonl --families $PLAN/families.json $IDARGS;;
  e2only)
    python -m eval.seal2cap e2only --manifest $MANIFEST --out $OUT --dest $LISTDIR --gate-dir $GATEDIR $IDARGS;;
  readiness)
    python -m eval.seal2cap readiness --manifest $MANIFEST --out $OUT --queue $QUEUE --dest $LISTDIR --ids $LISTDIR/confirm2_plates_all4.txt;;
  joincheck)
    rc=0
    for a in T2 rep2 rep3; do
      python -m tools.confirmcap_meta_join_check --ids $LISTDIR/confirm2_plates_all4.txt --summary $LISTDIR/confirm2cap_summary.json --stock-root $GEN/scans --t2-root $OUT/$a/scans --out $LISTDIR/meta_join_check_$a.json || rc=1
    done
    exit $rc;;
  finalize)
    python -m tools.seal2_finalize --out $OUT --lists $LISTDIR --manifest $MANIFEST --live $LIVE --queue $QUEUE --nd $ND --families $PLAN/families.json;;
  *) echo "unknown STAGE $STAGE"; exit 2;;
esac
