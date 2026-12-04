#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=00:40:00
#SBATCH --nice=2000
#SBATCH --job-name=par_pre
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/par/logs/%x-%j.out
# Posereal pre-flight (docs/POSE_REALISTIC.md sections 2.2, 7, 8: O10, O14; gate G1; amendment A5): ONE task (plan: < 0.2 task-hours; --time = 3 x that, rounded up).  First the LINK FARM of A5,
# $ORIG/<arm>/{scans,specs}/<scene> (symbolic links to the true scan and spec directories named by the lowring lists $LISTS/<arm>.txt: T0 = the STOCK scans of T0.txt, 15 plates under segbench/scans and
# 6 under mf3dplate/pilot_v2/scans, T2 / T6s / T6 = lowring/arms/<arm>; inputs stay read-only; idempotent; any missing target fails the task with exit 4 and no link is made), then for every scene
# of the plate list and every arm, through the farm: the scan, its spec and every per-frame file exist (O10); the spec carries no recipe flag that rescales the pose noise (O14: `rot` / `traj` fail the gate,
# any recipe is reported); the generator at stock parameters reproduces the scan's own frames.jsonl to 1e-9, kappa = 0 equals the spec GT exactly, T6s equals its parent at the kept indices and the parent
# must be found (G1: 84 scans).  Exits non-zero on any failure (the afterok chain then stops).  Writes $OUT/pre/farm.json (every link) and $OUT/pre/g1.json (read by the aggregation).
#   env (export, then --export=ALL): CODE (scripts/bouchet/par_deploy.sh); optional ORIG (default $S/par/orig, the farm), LISTS (default $S/lowring/lists), SCENES (default $S/lowring/lists/plates21.txt),
#        OUT (default $S/par), ARMS (T0,T2,T6s,T6)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ORIG=${ORIG:-$S/par/orig}; LISTS=${LISTS:-$S/lowring/lists}; SCENES=${SCENES:-$S/lowring/lists/plates21.txt}; OUT=${OUT:-$S/par}; ARMS=${ARMS:-T0,T2,T6s,T6}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
mkdir -p $OUT/arms $OUT/out $OUT/lists $OUT/pre $OUT/gates $OUT/cons $OUT/logs
S0=$(date +%s)
[ -f "$SCENES" ] || { echo "no scene list $SCENES"; exit 2; }
[ -f "$CODE/results/lowring/dev/items.csv" ] || { echo "published rows missing in the deploy: $CODE/results/lowring/dev/items.csv"; exit 2; }
while read -r SID _; do                                    # the DEV-40 list of the volseg study (the DEV list of every DEV document; no TEST scene)
  [ -n "$SID" ] || continue
  grep -qE "/${SID}\$" $P/volseg/lists/all.txt || { echo "REFUSED: $SID is not in the DEV-40 list"; exit 3; }
done < "$SCENES"
python -u -m eval.par_posereal farm --lists $LISTS --arms $ARMS --scenes $SCENES --out $ORIG --report $OUT/pre/farm.json < /dev/null
rcf=$?
if [ "$rcf" != 0 ]; then                                   # a missing target: nothing was linked, G1 is not run (no half farm to read)
  echo "$(date -Is) par_pre job ${SLURM_JOB_ID:-} link farm FAILED rc=$rcf wall $(( $(date +%s) - S0 ))s arms [$ARMS] report $OUT/pre/farm.json (G1 not run)" >> $OUT/STATUS.md
  exit 4
fi
python -u -m eval.par_posereal check --arms $ARMS --orig-root $ORIG --scenes $SCENES --out $OUT/pre/g1.json < /dev/null
rc=$?
echo "$(date -Is) par_pre job ${SLURM_JOB_ID:-} rc=$rc wall $(( $(date +%s) - S0 ))s arms [$ARMS] farm $ORIG G1 report $OUT/pre/g1.json" >> $OUT/STATUS.md
exit $rc
