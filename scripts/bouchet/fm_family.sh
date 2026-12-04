#!/bin/bash
# FAMILY M (masks-first), one root, as ONE dependency chain of CPU jobs (job-name prefix fm_; --nice 1000; no GPU; wait for the id in $M_ROOT/LAST_JOB).
#   bash scripts/bouchet/fm_family.sh CODE AUTO_ROOT M_ROOT          (login node, bash only; CODE = fm_deploy.sh output)
#     AUTO_ROOT  a root written by eval.frozen_run whose runs/<arm>/<set>/<scene>.masks/ exist (the primary sealed root `main`, or a DEV root re-run with the audited code, AUTO_RUN=1).  It is only READ.
#     M_ROOT     a NEW root (refused when it exists, lies inside a sealed tree, or is AUTO_ROOT); receives lists/, cache/, kcal_cache.json (copies), runs/<arm>/<set>/<scene>.json + .lift.npz
#   env: ARMS (BASE,CAP,SEG,FROZEN1)  CAPS (T0,T2 | R)  CAPARG ("" | "--cap R")  NSH (array size, 8)  AUTO_RUN (1: first run the automatic arms on AUTO_ROOT, which fm_prep_auto.sh prepared)
#        SCORE (1: eval.frozen_score rows for M_ROOT)  SCORE_AUTO (1: also for AUTO_ROOT; default = AUTO_RUN)  META (scorer metadata json, needed with SCORE=1)  JOBPFX (fm)  TIME (06:00:00)  AFTER (job id to wait for)
# Chain: [auto run (array) -> auto price] -> prep (copy lists / cache / kcal cache) -> M run (array) -> M price -> [score]
set -euo pipefail
CODE=${1:?CODE}; AUTO=$(readlink -f "${2:?AUTO_ROOT}"); M=$(readlink -f -m "${3:?M_ROOT}")
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
ARMS=${ARMS:-BASE,CAP,SEG,FROZEN1}; CAPS=${CAPS:-T0,T2}; CAPARG=${CAPARG:-}; NSH=${NSH:-8}; AUTO_RUN=${AUTO_RUN:-0}; SCORE=${SCORE:-1}; SCORE_AUTO=${SCORE_AUTO:-$AUTO_RUN}; JOBPFX=${JOBPFX:-fm}; TIME=${TIME:-06:00:00}
case "$M" in *frozen/confirm*|*confirmcap*|*nightgen2*) echo "FATAL: M_ROOT $M is inside a sealed tree"; exit 1;; esac
[ "$M" != "$AUTO" ] || { echo "FATAL: M_ROOT is AUTO_ROOT"; exit 1; }
test ! -e "$M/runs" -a ! -e "$M/RUN_MARKER" || { echo "FATAL: $M already holds a family-M run"; exit 1; }
mkdir -p "$M" "$S/famm/logs"; echo "$(date -Is) $USER code=$CODE auto=$AUTO" > "$M/RUN_MARKER"
export CODE NSH
SB="sbatch --parsable --export=ALL --nice=1000 --time=$TIME"
dep() { [ -n "${PREV:-}" ] && echo "--dependency=afterany:$PREV" || echo ""; }
PREV="${AFTER:-}"
if [ "$AUTO_RUN" = 1 ]; then
  PREV=$(ROOT=$AUTO PYMOD=eval.frozen_run PYARGS="run --root $AUTO --arms $ARMS $CAPARG --poses arkit" SHARD=1 $SB $(dep) --array=0-$((NSH-1)) --job-name=${JOBPFX}_auto $CODE/scripts/bouchet/fm_cpu.sbatch)
  PREV=$(ROOT=$AUTO PYMOD=eval.frozen_run PYARGS="price --root $AUTO --arms $ARMS $CAPARG" $SB $(dep) --job-name=${JOBPFX}_autoprice $CODE/scripts/bouchet/fm_cpu.sbatch)
fi
PREV=$($SB $(dep) --job-name=${JOBPFX}_prep --cpus-per-task=1 --mem=4G --partition=day --account=cpsc4900 --output=$S/famm/logs/%x-%j.out --wrap "set -e; cp -r $AUTO/lists $M/lists; [ -d $AUTO/cache ] && cp -r $AUTO/cache $M/cache; [ -f $AUTO/kcal_cache.json ] && cp $AUTO/kcal_cache.json $M/kcal_cache.json; echo prepared $M")
PREV=$(ROOT=$M PYMOD=eval.famm_run PYARGS="run --auto-root $AUTO --root $M --arms $ARMS $CAPARG --poses arkit" SHARD=1 $SB $(dep) --array=0-$((NSH-1)) --job-name=${JOBPFX}_m $CODE/scripts/bouchet/fm_cpu.sbatch)
PREV=$(ROOT=$M PYMOD=eval.famm_run PYARGS="price --root $M --arms $ARMS $CAPARG" $SB $(dep) --job-name=${JOBPFX}_mprice $CODE/scripts/bouchet/fm_cpu.sbatch)
if [ "$SCORE" = 1 ]; then
  META_ARG=""; [ -n "${META:-}" ] && META_ARG="--meta $META"
  if [ "$SCORE_AUTO" = 1 ]; then
    PREV=$(ROOT=$AUTO PYMOD=eval.frozen_score PYARGS="rows --root $AUTO --out $AUTO/score_rows --arms $ARMS $META_ARG" $SB $(dep) --job-name=${JOBPFX}_scoreA --mem=32G $CODE/scripts/bouchet/fm_cpu.sbatch)
  fi
  PREV=$(ROOT=$M PYMOD=eval.frozen_score PYARGS="rows --root $M --out $M/score_rows --arms $ARMS $META_ARG" $SB $(dep) --job-name=${JOBPFX}_scoreM --mem=32G $CODE/scripts/bouchet/fm_cpu.sbatch)
fi
echo "$PREV" > "$M/LAST_JOB"
echo "$(date -Is) family M chain submitted: auto=$AUTO m=$M arms=$ARMS caps=$CAPS auto_run=$AUTO_RUN score=$SCORE last job $PREV (wait for it)" | tee -a "$S/famm/STATUS.log"
