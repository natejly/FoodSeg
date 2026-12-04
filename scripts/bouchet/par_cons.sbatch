#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=00:20:00
#SBATCH --nice=2000
#SBATCH --job-name=par_cons
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/par/logs/%x-%A_%a.out
# Posereal match check (docs/POSE_REALISTIC.md section 2.5; amendment A1.3: run after Look 1 whatever it shows): one task per scene, `eval.posefix_consist run --cond D --nsub 24` (library, unchanged;
# condition D only: condition G would call the harness gt_poses) on the T0 scans under C0, R1, RF and the T6 scans under C0, RF = 5 scans per scene, about 48 s each (measured with 4 threads).  Results
# $OUT/cons/<arm>__<cond>/<scene>.D.n24.json; the table is made by `python -m eval.par_posereal_agg cons --cons-root $OUT/cons` (reported next to the real statistics, never used to tune).
# --time = 3 x (5 scans x 48 s x 1.25), rounded up, with room for 2 threads instead of 4.  posefix_consist records a failure as an error json and exits 0: such a result counts as failed here and is removed.
#   env (export, then --export=ALL): CODE; optional SCENES (default $S/lowring/lists/plates21.txt), ORIG (default $S/par/orig: the link farm of amendment A5, built by par_pre), OUT (default $S/par),
#        VAR (default $OUT/arms), ARMS (T0,T2,T6s,T6)
#   submit: sbatch --array=0-20%16 --export=ALL scripts/bouchet/par_cons.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ARMS=${ARMS:-T0,T2,T6s,T6}; SCENES=${SCENES:-$S/lowring/lists/plates21.txt}; ORIG=${ORIG:-$S/par/orig}; OUT=${OUT:-$S/par}; VAR=${VAR:-$OUT/arms}; K=${SLURM_ARRAY_TASK_ID:-0}
JID=${SLURM_ARRAY_JOB_ID:-${SLURM_JOB_ID:-}}
SID=$(awk -v k=$((K + 1)) 'NR == k { print $1 }' "$SCENES"); [ -n "$SID" ] || { echo "no scene at index $K of $SCENES"; exit 2; }
grep -qE "/${SID}\$" $P/volseg/lists/all.txt || { echo "REFUSED: $SID is not in the DEV-40 list"; exit 3; }
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2          # 2 threads as every par_ job
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
mkdir -p $OUT/lists $OUT/cons
PLAN=$OUT/lists/plan_cons_${SID}.tsv
python -u -m eval.par_posereal plan --tier cons --arms "$ARMS" --scene "$SID" --orig-root "$ORIG" --var-root "$VAR" --lists "$OUT/lists" > "$PLAN" < /dev/null || { echo "plan failed"; exit 4; }
rc=0; S0=$(date +%s)
while IFS=$'\t' read -r TAG SCAN; do
  [ -f "$SCAN/gt.json" ] || { echo "MISSING scan of $TAG: $SCAN"; rc=5; continue; }
  F=$OUT/cons/$TAG/$SID.D.n24.json
  python -c 'import json, sys; sys.exit(0 if "error" not in json.load(open(sys.argv[1])) else 1)' "$F" < /dev/null 2>/dev/null || rm -f "$F"        # an earlier errored result would be skipped by posefix_consist
  python -u -m eval.posefix_consist run "$SCAN" --cond D --out "$OUT/cons/$TAG" --nsub 24 < /dev/null || rc=$?
  python -c 'import json, sys; sys.exit(0 if "error" not in json.load(open(sys.argv[1])) else 1)' "$F" < /dev/null 2>/dev/null || { echo "run $TAG of $SID failed or is missing"; rm -f "$F"; rc=6; }
done < "$PLAN"
echo "$(date -Is) par_cons job ${JID}_${K} scene $SID rc=$rc wall $(( $(date +%s) - S0 ))s" >> $OUT/STATUS.md
exit $rc
