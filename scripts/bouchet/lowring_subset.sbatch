#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=01:00:00
#SBATCH --job-name=lowring_subset
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/lowring/logs/%x-%A_%a.out
# Low-ring study: T6s = the 48-frame subset (index % 4 != 3) of every T6 scan, symlink scans + rebuilt underside (eval.lowring_subset).  env: CODE, SCENES (file, one id per line), SRC (default T6), DST (default T6s), ARMROOT
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; SCENES=${SCENES:?}; SRC=${SRC:-T6}; DST=${DST:-T6s}; ARMROOT=${ARMROOT:-$S/lowring/arms}; K=${SLURM_ARRAY_TASK_ID:-0}
SID=$(sed -n "$((K + 1))p" "$SCENES"); [ -n "$SID" ] || exit 2
grep -qE "/${SID}\$" $P/volseg/lists/all.txt || { echo "REFUSED: $SID not in DEV-40"; exit 3; }
[ -f $ARMROOT/$SRC/scans/$SID/gt.json ] || { echo "no $SRC scan of $SID yet"; exit 0; }
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline
python -m eval.lowring_subset --src $ARMROOT/$SRC/scans/$SID --out $ARMROOT/$DST/scans/$SID --rule t6s --specs-link
