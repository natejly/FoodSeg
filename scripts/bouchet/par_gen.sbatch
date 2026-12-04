#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=00:20:00
#SBATCH --nice=2000
#SBATCH --job-name=par_gen
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/par/logs/%x-%A_%a.out
# Posereal variant generation (docs/POSE_REALISTIC.md section 2.2): one task per scene, every arm: the symlink-copy variants of the scan with regenerated exported poses, under
# $OUT/arms/<arm>__<tag>/scans/<scene> (42 variant directories per scene: G, RF, R1, R2, RT, K25, K50, RFk1, RFk2, RFlo, RFhi; C0 uses the original scans, the refinement-off twins reuse the variants of their
# on-conditions).  Numpy only; a variant that exists complete with the same parameters is skipped.  Non-zero exit if any scan is missing or any variant failed.
#   env (export, then --export=ALL): CODE; optional ORIG (default $S/lowring/arms), SCENES (default $S/lowring/lists/plates21.txt), OUT (default $S/par), ARMS (T0,T2,T6s,T6), TAGS (default all)
#   submit: sbatch --array=0-20%16 --export=ALL scripts/bouchet/par_gen.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ORIG=${ORIG:-$S/lowring/arms}; SCENES=${SCENES:-$S/lowring/lists/plates21.txt}; OUT=${OUT:-$S/par}; ARMS=${ARMS:-T0,T2,T6s,T6}; TAGS=${TAGS:-all}; K=${SLURM_ARRAY_TASK_ID:-0}
SID=$(sed -n "$((K + 1))p" "$SCENES"); [ -n "$SID" ] || { echo "no scene at index $K of $SCENES"; exit 2; }
grep -qE "/${SID}\$" $P/volseg/lists/all.txt || { echo "REFUSED: $SID is not in the DEV-40 list"; exit 3; }
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
S0=$(date +%s)
python -u -m eval.par_posereal gen --arms $ARMS --scene $SID --orig-root $ORIG --out $OUT/arms --tags $TAGS < /dev/null
rc=$?
echo "$(date -Is) par_gen job ${SLURM_JOB_ID:-}_${K} scene $SID rc=$rc wall $(( $(date +%s) - S0 ))s arms [$ARMS] tags $TAGS" >> $OUT/STATUS.md
exit $rc
