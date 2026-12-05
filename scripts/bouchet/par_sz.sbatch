#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=01:15:00
#SBATCH --nice=2000
#SBATCH --job-name=par_sz
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/par/sz/logs/%x-%A_%a.out
# Posereal size supplement (docs/POSE_REALISTIC.md amendment A6): ONE script for the arrays par_sz_dev, par_sz_rf, par_sz_c0, par_sz_g and par_sz_vrf (sbatch --job-name sets the name); no GPU.  Array task K takes the scenes
# [K x CHUNK, (K + 1) x CHUNK) of the run list of its set (`eval.par_size plan`; a task past the end of the list, which is shorter when scenes failed G1, does nothing and succeeds) and, for each of them, both captures and
# every condition: `eval.par_size run` generates the variant (RF, G; gate G1 inside) in the task-local work directory $OUT/work/<jobid>_<K>, runs `eval.corrfit_dual_run` UNCHANGED on it (`--paths --poses pipeline --depth
# pipeline --masks gt --retry-errors`: shipped sensing, GT masks, shipped refinement, correction off; C0: on the original scan), writes <OUT>/out/<set>/<capture>__<cond>/<scene>.json and its sidecar side/<scene>.json
# (gate on / off, views, sigma in mm, refinement accepted / refused), removes the variant, skips what is done and retries what errored.  A scene that is not on the run list is refused (exit 3).
#   env (export, then --export=ALL):  CODE;  SET (S285 | V95 | D21);  CONDS (RF | G | C0, comma list);  CHUNK (scenes per task)
#        optional: CAPS (default T0,T2);  OUT (default $S/par/sz);  LIST (default $OUT/lists/$SET.run.txt; the C0 array: $OUT/lists/S285.c0.run.txt);  ORIG (link farm; default $OUT/orig, for D21 the farm of
#        amendment A5 $S/par/orig);  GATE=g6 (D21: the task grades gate G6 of its scenes with `eval.par_size_agg g6 --strict`: exit 3 on STOP, 6 when a scan has no valid result);  BUDGET_JOB / BUDGET_H (A6 item 9: the task
#        stops with exit 7 when the task-hours of that job in $OUT/STATUS.md exceed BUDGET_H; set for the arrays that follow par_sz_rf);  SZ_MANIFEST / SZ_SPLIT (a manifest / split file for the runner; the cluster uses its defaults)
#        ALLOW_V95_G=1 (V95 under G is not run unless asked for, A6 item 5: refused without it; C0 runs only on the C0 subset list of S285 (A6 item 3) and on D21, never on V95)
#   exit: 0 ok | 2 no run list (a set that par_sz_pre did not run, A6 item 6, has none) | 3 refused (a condition A6 does not run, a scene off the list) or G6 STOP | 6 a scan failed or has no result | 7 budget stop, or the G6 gate crashed
#   status line: $OUT/STATUS.md (never $S/par/STATUS.md);  logs: $OUT/logs.  Nothing is written outside $OUT; every input is read-only.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; SET=${SET:?}; CONDS=${CONDS:?}; CHUNK=${CHUNK:?}; CAPS=${CAPS:-T0,T2}; OUT=${OUT:-$S/par/sz}
LIST=${LIST:-$OUT/lists/$SET.run.txt}
if [ "$SET" = D21 ]; then ORIG=${ORIG:-$S/par/orig}; else ORIG=${ORIG:-$OUT/orig}; fi
K=${SLURM_ARRAY_TASK_ID:-0}; JID=${SLURM_ARRAY_JOB_ID:-${SLURM_JOB_ID:-}}; JNAME=${SLURM_JOB_NAME:-par_sz}
CONDS=${CONDS// /,}; CAPS=${CAPS// /,}
mkdir -p $OUT
status() {   # status RC EXTRA WALL: one line of $OUT/STATUS.md
  echo "$(date -Is) par_sz job ${JNAME}/${JID}_${K} set $SET conds [$CONDS] caps [$CAPS] scenes ${FIRST:--}..${LAST:--} n=${N:-0} rc=$1 $2wall $3s" >> $OUT/STATUS.md
}
refuse() { echo "REFUSED: $1"; status 3 "refused " 0; exit 3; }
case ",$CONDS," in                                    # the conditions A6 runs: C0 only on the 16-scene subset of S285 (item 3) and on D21; V95 only under RF unless asked for (item 5)
  *,C0,*) [ "$SET" = D21 ] || [ "$LIST" = "$OUT/lists/S285.c0.run.txt" ] || refuse "C0 runs only on the C0 subset list of S285 (A6 item 3): LIST=$OUT/lists/S285.c0.run.txt, got SET=$SET LIST=$LIST" ;;
esac
if [ "$SET" = V95 ]; then
  case ",$CONDS," in
    *,C0,*) refuse "C0 is not run on V95 (A6 items 3 and 5)" ;;
    *,G,*) [ "${ALLOW_V95_G:-}" = 1 ] || refuse "V95 under G is not run unless asked for (A6 item 5): ALLOW_V95_G=1 after the planner asked" ;;
  esac
fi
if [ ! -s "$LIST" ]; then
  echo "no run list $LIST (par_sz_pre writes it for a set only when at most 5 % of its scenes fail G1, A6 item 6)"
  [ ! -s "$OUT/pre/NOT_RUN.txt" ] || echo "par_sz_pre did not run: $(tr '\n' ' ' < "$OUT/pre/NOT_RUN.txt") (see $OUT/pre/pre_sz.json and g1_sz.json)"
  status 2 "no-list " 0; exit 2
fi
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONDONTWRITEBYTECODE=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
mkdir -p $OUT/out $OUT/gates $OUT/work $OUT/logs
if [ -n "${BUDGET_JOB:-}" ]; then          # A6 item 9: after par_sz_rf the later arrays are cancelled when it used more than 40 task-hours; the tasks end at once, the planner decides
  python -u -m eval.par_size budget --status $OUT/STATUS.md --job "$BUDGET_JOB" --max-hours "${BUDGET_H:-40}" < /dev/null
  brc=$?
  [ "$brc" = 0 ] || { echo "budget stop: the budget check of $BUDGET_JOB (limit ${BUDGET_H:-40} task-hours, A6 item 9) exited $brc (7 = over the budget, anything else = the check itself failed)"; status 7 "budget-stop " 0; exit 7; }
fi
SCENES=$(python -u -m eval.par_size plan --list "$LIST" --chunk "$CHUNK" --index "$K" < /dev/null) || { echo "plan failed"; status 2 "plan-failed " 0; exit 2; }
if [ -z "$SCENES" ]; then
  echo "no scene at index $K of $LIST (chunk $CHUNK): nothing to do"; status 0 "empty " 0; exit 0
fi
FIRST=$(printf '%s\n' "$SCENES" | head -n 1); LAST=$(printf '%s\n' "$SCENES" | tail -n 1); N=$(printf '%s\n' "$SCENES" | wc -l)
SC=$(printf '%s' "$SCENES" | tr '\n' ',' | sed 's/,$//')
WORK=$OUT/work/${JID}_${K}; rm -rf "$WORK"; mkdir -p "$WORK"
trap 'rm -rf "$WORK"' EXIT
rc=0; S0=$(date +%s)
python -u -m eval.par_size run --set "$SET" --conds "$CONDS" --caps "$CAPS" --list "$LIST" --scenes "$SC" --orig "$ORIG" --out $OUT/out --work "$WORK" \
  ${SZ_MANIFEST:+--manifest "$SZ_MANIFEST"} ${SZ_SPLIT:+--split-json "$SZ_SPLIT"} < /dev/null || rc=$?
G6=
if [ "${GATE:-}" = g6 ] && [ "$rc" = 0 ]; then       # gate G6 of THIS task's scenes against the committed tier-1 and twin rows; a STOP is the exit code the chain depends on
  G6OUT=$(python -u -m eval.par_size_agg g6 --root $OUT/out --scenes "$SC" --caps "$CAPS" --strict --out "$OUT/gates/g6_${FIRST}_${LAST}.json" < /dev/null); g6rc=$?
  echo "$G6OUT"
  G6S=$(printf '%s\n' "$G6OUT" | awk '/^G6 / { print $2; exit }'); G6S=${G6S:-unknown}
  G6="g6=$G6S "
  case "$g6rc" in
    0) [ "$G6S" != unknown ] || rc=7 ;;
    3) rc=3 ;;                                         # G6 STOP
    4) echo "a scan of this task has no valid result"; rc=6 ;;
    *) rc=7 ;;                                         # the gate itself crashed
  esac
  [ "$G6S" != STOP ] || rc=3                           # a printed STOP is a STOP whatever the exit code said
fi
status "$rc" "$G6" "$(( $(date +%s) - S0 ))"
exit $rc
