#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=00:30:00
#SBATCH --nice=2000
#SBATCH --job-name=par_cons
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/par/logs/%x-%A_%a.out
# Posereal match check (docs/POSE_REALISTIC.md section 2.5; amendment A1.3: run after Look 1 whatever it shows): one task per scene, `eval.posefix_consist run --cond D --nsub 24` (library, unchanged;
# condition D only: condition G would call the harness gt_poses) on the T0 scans under C0, R1, RF and the T6 scans under C0, RF = 5 scans per scene, about 48 s each.  Results
# $OUT/cons/<arm>__<cond>/<scene>.D.n24.json; the table is made by `python -m eval.par_posereal_agg cons --cons-root $OUT/cons` (reported next to the real statistics, never used to tune).
#   env (export, then --export=ALL): CODE; optional SCENES (default $S/lowring/lists/plates21.txt), ORIG (default $S/lowring/arms), VAR (default $S/par/arms), OUT (default $S/par), ARMS (T0,T2,T6s,T6)
#   submit: sbatch --array=0-20%16 --export=ALL scripts/bouchet/par_cons.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ARMS=${ARMS:-T0,T2,T6s,T6}; SCENES=${SCENES:-$S/lowring/lists/plates21.txt}; ORIG=${ORIG:-$S/lowring/arms}; VAR=${VAR:-$S/par/arms}; OUT=${OUT:-$S/par}; K=${SLURM_ARRAY_TASK_ID:-0}
SID=$(sed -n "$((K + 1))p" "$SCENES"); [ -n "$SID" ] || { echo "no scene at index $K of $SCENES"; exit 2; }
grep -qE "/${SID}\$" $P/volseg/lists/all.txt || { echo "REFUSED: $SID is not in the DEV-40 list"; exit 3; }
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2          # 2 threads as every par_ job (the plan's ~48 s per scan was measured with posefix_consist.sbatch's 4: check the first log)
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
mkdir -p $OUT/lists $OUT/cons
PLAN=$OUT/lists/plan_cons_${SID}.tsv
python -u -m eval.par_posereal plan --tier cons --arms "$ARMS" --scene "$SID" --orig-root "$ORIG" --var-root "$VAR" --lists "$OUT/lists" > "$PLAN" < /dev/null || { echo "plan failed"; exit 4; }
rc=0; S0=$(date +%s)
while IFS=$'\t' read -r TAG SCAN; do
  [ -f "$SCAN/gt.json" ] || { echo "MISSING scan of $TAG: $SCAN"; rc=5; continue; }
  python -u -m eval.posefix_consist run "$SCAN" --cond D --out "$OUT/cons/$TAG" --nsub 24 < /dev/null || rc=$?
  [ -s "$OUT/cons/$TAG/$SID.D.n24.json" ] || { echo "no result for $TAG $SID"; rc=6; }
done < "$PLAN"
echo "$(date -Is) par_cons job ${SLURM_JOB_ID:-}_${K} scene $SID rc=$rc wall $(( $(date +%s) - S0 ))s" >> $OUT/STATUS.md
exit $rc
