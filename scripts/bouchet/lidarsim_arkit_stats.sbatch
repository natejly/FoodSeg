#!/bin/bash
#SBATCH --job-name=lidarsim_arkit_stats
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/lidarsim/logs/%x-%j.out
# lidarsim: measure real iPad-LiDAR (ARKitScenes upsampling-validation subset, ROOM-SCALE) error / edge / spectrum /
# confidence / temporal statistics.  Standalone script (numpy/scipy/PIL), run with python -I from a work dir that is NOT the
# data dir.  The data are untrusted: no code is executed from them, only PNG / text loaders.
# env: CODE (dir holding lidarsim_arkit_stats.py), optional DATA (default $S/lidarsim), OUT (default $S/lidarsim/out)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:-$S/lidarsim/code}; DATA=${DATA:-$S/lidarsim}; OUT=${OUT:-$S/lidarsim/out}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
mkdir -p $OUT $S/lidarsim/logs $S/lidarsim/work; cd $S/lidarsim/work
S0=$(date +%s)
python -I $CODE/lidarsim_arkit_stats.py --selftest || { echo "selftest FAILED"; exit 2; }
python -I -u $CODE/lidarsim_arkit_stats.py \
  --root $DATA/arkit --intr $DATA/arkit_raw_intr --val-attrs $DATA/arkit_meta/val_attributes.csv \
  --seq $DATA/arkit_raw_seq --out $OUT --boot 500 --seq-max-frames 150
RC=$?
echo "$(date -Is) lidarsim_arkit_stats job ${SLURM_JOB_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s out=$OUT" >> $P/lidarsim/STATUS.md
exit $RC
