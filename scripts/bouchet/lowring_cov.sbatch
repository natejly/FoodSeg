#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=01:30:00
#SBATCH --job-name=lowring_cov
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/lowring/logs/%x-%A_%a.out
# Low-ring study (docs/LOW_RING.md amendment (f)): coverage of one DEV scene for every arm of $ARMS (observed share of the seeable surface samples, clean depth + GT poses): eval.lowring_oracle coverage.
#   env: CODE, SCENES (file, one id per line), ARMS (T0 = the stock scan of lists/all.txt), ORACLE (dir with <scene>.npz of `lowring_oracle oracle`), COV_OUT (default $S/lowring/cov -> COV_OUT/<arm>/<scene>.json; NOT OUT: the volume stage exports OUT=$S/lowring/out and the files landed there once)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; SCENES=${SCENES:?}; ARMS=${ARMS:?}; ORACLE=${ORACLE:?}; OUT=${COV_OUT:-$S/lowring/cov}; K=${SLURM_ARRAY_TASK_ID:-0}
SID=$(sed -n "$((K + 1))p" "$SCENES"); [ -n "$SID" ] || exit 2
grep -qE "/${SID}\$" $P/volseg/lists/all.txt || { echo "REFUSED: $SID not in DEV-40"; exit 3; }
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline OMP_NUM_THREADS=2; cd $CODE/pipeline
rc=0
for ARM in $ARMS; do
  if [ "$ARM" = T0 ]; then SD=$(awk -F'\t' -v s=$SID '$2 ~ "/"s"$" {print $2}' $S/lowring/lists/all.txt); else SD=$S/lowring/arms/$ARM/scans/$SID; fi
  [ -f $SD/gt.json ] || { echo "no scan $ARM $SID"; continue; }
  mkdir -p $OUT/$ARM
  python -m eval.lowring_oracle coverage --oracle $ORACLE/$SID.npz --scan $SD > $OUT/$ARM/$SID.json || rc=$?
done
exit $rc
