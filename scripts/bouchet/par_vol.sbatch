#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=01:30:00
#SBATCH --nice=2000
#SBATCH --job-name=par_vol
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/par/logs/%x-%A_%a.out
# Posereal volume stage (docs/POSE_REALISTIC.md sections 3 and 7): eval.par_posereal_run (= eval.lowring_run = eval.surfbias_run, GT masks, oracle names, learned correction OFF, rung B, shipped refinement
# ON or OFF per condition; plus a sidecar <scene>.pose.json per run) on ONE scene per array task, for every arm and every condition of the wave TIER, as listed by `eval.par_posereal plan`.
# Used under the job names par_smoke (TIER=smoke), par_vol_t1, par_vol_t2, par_vol_t3 (sbatch --job-name overrides the header).  Inputs read-only under $S/lowring; results $OUT/out/<arm>__<cond>/B/...
# TIER: smoke = C0 (rungs B and P: the published P re-run on the original) and G for the arms in ARMS; 1 = C0 G RF + the off twins C0off RFoff; 2 = R1 R2 RT K25 K50 + R1off R2off; 3 = RFk1 RFk2 RFlo RFhi.
# For TIER smoke and 1 the task then grades gates G2 / G3 of ITS scene against the published rows (graded, amendment A1.7) and exits 3 on STOP; it also exits non-zero when any run json holds an error.
#   env (export, then --export=ALL): CODE, TIER; optional ARMS (T0,T2,T6s,T6), CONDS (comma list overriding the tier), SCENES (default $S/lowring/lists/plates21.txt), ORIG (default $S/lowring/arms),
#        VAR (default $S/par/arms), OUT (default $S/par)
#   submit: sbatch --job-name=par_vol_t1 --array=0-20%16 --export=ALL scripts/bouchet/par_vol.sbatch      (scripts/bouchet/par_chain.sh submits the whole tier-1 chain)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; TIER=${TIER:?}; ARMS=${ARMS:-T0,T2,T6s,T6}; SCENES=${SCENES:-$S/lowring/lists/plates21.txt}; ORIG=${ORIG:-$S/lowring/arms}; VAR=${VAR:-$S/par/arms}; OUT=${OUT:-$S/par}; K=${SLURM_ARRAY_TASK_ID:-0}
SID=$(sed -n "$((K + 1))p" "$SCENES"); [ -n "$SID" ] || { echo "no scene at index $K of $SCENES"; exit 2; }
grep -qE "/${SID}\$" $P/volseg/lists/all.txt || { echo "REFUSED: $SID is not in the DEV-40 list"; exit 3; }
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
mkdir -p $OUT/lists $OUT/out $OUT/gates
PLAN=$OUT/lists/plan_${TIER}_${SID}.tsv
python -u -m eval.par_posereal plan --tier "$TIER" --arms "$ARMS" --scene "$SID" --orig-root "$ORIG" --var-root "$VAR" --lists "$OUT/lists" ${CONDS:+--conds "$CONDS"} > "$PLAN" < /dev/null || { echo "plan failed"; exit 4; }
rc=0; S0=$(date +%s)
while IFS=$'\t' read -r TAG LIST REFINE RUNGS SCAN; do
  KW='{}'; [ "$REFINE" = off ] && KW='{"pose_refine": false}'
  [ -f "$SCAN/gt.json" ] || { echo "MISSING scan of $TAG: $SCAN"; rc=5; continue; }
  python -u -m eval.par_posereal_run --list "$LIST" --out "$OUT/out" --tag "$TAG" --rungs "$RUNGS" --kw "$KW" < /dev/null || rc=$?
  for RG in ${RUNGS//,/ }; do                        # surfbias_run records an error in the run json and goes on: a missing or errored json is a failed run
    python -c 'import json, sys; sys.exit(0 if "error" not in json.load(open(sys.argv[1])) else 1)' "$OUT/out/$TAG/$RG/$TAG/$SID.json" < /dev/null 2>/dev/null || { echo "run $TAG rung $RG of $SID failed or is missing"; rc=6; }
  done
done < "$PLAN"
case "$TIER" in
  smoke|1)
    python -u -m eval.par_posereal_agg gates --runs "$OUT/out" --published "$CODE/results/lowring/dev/items.csv" --arms "$ARMS" --scenes "$SID" --strict --out "$OUT/gates/gates_${TIER}_${SID}.json" < /dev/null || rc=3 ;;
esac
echo "$(date -Is) par_vol job ${SLURM_JOB_NAME:-}/${SLURM_JOB_ID:-}_${K} tier $TIER scene $SID rc=$rc wall $(( $(date +%s) - S0 ))s arms [$ARMS]" >> $OUT/STATUS.md
exit $rc
