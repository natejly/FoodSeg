#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=01:20:00
#SBATCH --nice=2000
#SBATCH --job-name=par_vol
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/par/logs/%x-%A_%a.out
# Posereal volume stage (docs/POSE_REALISTIC.md sections 3 and 7): eval.par_posereal_run (= eval.lowring_run = eval.surfbias_run, GT masks, oracle names, learned correction OFF, rung B, shipped refinement
# ON or OFF per condition; plus a sidecar <scene>.pose.json per run) on ONE scene per array task, for every arm and every condition of the wave TIER, as listed by `eval.par_posereal plan`.
# Used under the job names par_smoke (TIER=smoke), par_vol_t1, par_vol_t1b, par_vol_t2, par_vol_t3 (sbatch --job-name overrides the header).  Inputs read-only (through the link farm $ORIG, amendment A5); results $OUT/out/<arm>__<cond>/B/...
# TIER: smoke = C0 (rungs B and P: the published P re-run on the original) and G for the arms in ARMS; 1 = C0 G RF + the off twins C0off RFoff; 1b = the forced-carve twins C0c Gc RFc of tier 1 (amendment A2 item 4:
# `--kw '{"volume": "carve"}'`, refinement on, with the gate-sigma hook `--sigma-hook` of A2 item 5, armed in this tier only: A3 item 15); 2 = R1 R2 RT K25 K50 + R1off R2off; 3 = RFk1 RFk2 RFlo RFhi.
# The per-run `--kw` and the hook flag come from the plan (`eval.par_posereal plan`: columns 6 and 7), which takes them from the condition.
# --time: 3 x the planned task time (section 7: a task that exceeds 3 times its plan is cancelled and logged), rounded up: smoke 484 s per scene x 1.25 -> 00:30:00, tier 1 1282 s x 1.25 -> the header's
# 01:20:00, tier 1b 1188 s + the carve surcharge (about 86 s per scene) x 1.25 -> the header's 01:20:00, tier 2 1894 s x 1.25 -> pass --time=02:00:00, tier 3 1584 s x 1.25 -> pass --time=01:40:00.
# For TIER smoke and 1 the task then grades gates G2 / G3 of ITS scene against the published rows (graded, amendment A1.7 and A3.1; strict: a missing run or sidecar is a STOP) and exits 3 on STOP; for TIER 1b it
# grades gate G4 of ITS scene (the twins against the untwinned tier-1 runs, graded like G2); it also exits non-zero when a run json holds an error or a run has no sidecar (with the hook: no sigma record).
# A run json without its sidecar (or, with the hook, without a sigma record) is removed before the run, so that a resubmitted task redoes it (surfbias_run skips finished runs).
#   env (export, then --export=ALL): CODE, TIER; optional ARMS (T0,T2,T6s,T6), CONDS (comma list overriding the tier), SCENES (default $S/lowring/lists/plates21.txt), ORIG (default $S/par/orig: the link
#        farm of amendment A5, built by par_pre: T0 = the stock scans, T2 / T6s / T6 = the lowring arms), OUT (default $S/par), VAR (default $OUT/arms)
#   submit: sbatch --job-name=par_vol_t1 --array=0-20%16 --export=ALL scripts/bouchet/par_vol.sbatch      (scripts/bouchet/par_chain.sh submits the whole tier-1 chain)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; TIER=${TIER:?}; ARMS=${ARMS:-T0,T2,T6s,T6}; SCENES=${SCENES:-$S/lowring/lists/plates21.txt}; ORIG=${ORIG:-$S/par/orig}; OUT=${OUT:-$S/par}; VAR=${VAR:-$OUT/arms}; K=${SLURM_ARRAY_TASK_ID:-0}
JID=${SLURM_ARRAY_JOB_ID:-${SLURM_JOB_ID:-}}
SID=$(awk -v k=$((K + 1)) 'NR == k { print $1 }' "$SCENES"); [ -n "$SID" ] || { echo "no scene at index $K of $SCENES"; exit 2; }
grep -qE "/${SID}\$" $P/volseg/lists/all.txt || { echo "REFUSED: $SID is not in the DEV-40 list"; exit 3; }
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
mkdir -p $OUT/lists $OUT/out $OUT/gates
PLAN=$OUT/lists/plan_${TIER}_${SID}.tsv
python -u -m eval.par_posereal plan --tier "$TIER" --arms "$ARMS" --scene "$SID" --orig-root "$ORIG" --var-root "$VAR" --lists "$OUT/lists" ${CONDS:+--conds "$CONDS"} > "$PLAN" < /dev/null || { echo "plan failed"; exit 4; }
rc=0; S0=$(date +%s)
SIGMA_OK='import json, sys; sys.exit(0 if (json.load(open(sys.argv[1])).get("sigma") or {}).get("recorded") else 1)'
while IFS=$'\t' read -r TAG LIST REFINE RUNGS SCAN KW HOOK; do
  [ -n "${KW:-}" ] || { KW='{}'; [ "$REFINE" = off ] && KW='{"pose_refine": false}'; }        # the plan gives the --kw of the condition (the twins of tier 1b: {"volume": "carve"}); the old rule if a plan has no such column
  HOOKF=; [ "${HOOK:-0}" = 1 ] && HOOKF=--sigma-hook
  [ -f "$SCAN/gt.json" ] || { echo "MISSING scan of $TAG: $SCAN"; rc=5; continue; }
  for RG in ${RUNGS//,/ }; do                        # a finished run json without its sidecar (with the hook: without a sigma record) is redone (the hooks did not record it)
    D=$OUT/out/$TAG/$RG/$TAG
    if [ -f "$D/$SID.json" ]; then
      if [ ! -s "$D/$SID.pose.json" ]; then rm -f "$D/$SID.json"
      elif [ -n "$HOOKF" ] && ! python -c "$SIGMA_OK" "$D/$SID.pose.json" < /dev/null 2>/dev/null; then rm -f "$D/$SID.json"; fi
    fi
  done
  python -u -m eval.par_posereal_run --list "$LIST" --out "$OUT/out" --tag "$TAG" --rungs "$RUNGS" --kw "$KW" $HOOKF < /dev/null || rc=$?
  for RG in ${RUNGS//,/ }; do                        # surfbias_run records an error in the run json and goes on: a missing or errored json, or a run without sidecar, is a failed run
    D=$OUT/out/$TAG/$RG/$TAG
    python -c 'import json, sys; sys.exit(0 if "error" not in json.load(open(sys.argv[1])) else 1)' "$D/$SID.json" < /dev/null 2>/dev/null || { echo "run $TAG rung $RG of $SID failed or is missing"; rc=6; }
    [ -s "$D/$SID.pose.json" ] || { echo "run $TAG rung $RG of $SID has no sidecar"; rc=6; }
    [ -z "$HOOKF" ] || python -c "$SIGMA_OK" "$D/$SID.pose.json" < /dev/null 2>/dev/null || { echo "run $TAG rung $RG of $SID has no sigma record"; rc=6; }
  done
done < "$PLAN"
case "$TIER" in
  smoke|1)
    python -u -m eval.par_posereal_agg gates --runs "$OUT/out" --published "$CODE/results/lowring/dev/items.csv" --arms "$ARMS" --scenes "$SID" --strict --out "$OUT/gates/gates_${TIER}_${SID}.json" < /dev/null || rc=3 ;;
  1b)
    python -u -m eval.par_posereal_agg g4 --runs "$OUT/out" --published "$CODE/results/lowring/dev/items.csv" --arms "$ARMS" --scenes "$SID" --strict --out "$OUT/gates/gates_1b_${SID}.json" < /dev/null || rc=3 ;;
esac
echo "$(date -Is) par_vol job ${SLURM_JOB_NAME:-}/${JID}_${K} tier $TIER scene $SID rc=$rc wall $(( $(date +%s) - S0 ))s arms [$ARMS]" >> $OUT/STATUS.md
exit $rc
