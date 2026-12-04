#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --job-name=frz_score
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/frozen/logs/%x-%j.out
# FROZEN-1 scorer: eval.frozen_score all (rows of every arm x scene from the run JSONs + GT, then every statistic of docs/CONFIRM_PREREG.md sections 3-7 from the rows).
#   env: CODE ROOT [OUT (default $ROOT/score)] [SCORE_ARGS]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ROOT=${ROOT:?}; OUT=${OUT:-$ROOT/score}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
python -u -m eval.frozen_score all --root $ROOT --out $OUT ${SCORE_ARGS:-}
rc=$?
echo "$(date -Is) frz_score ${SLURM_JOB_ID:-} rc=$rc root $ROOT out $OUT" >> $S/frozen/STATUS.md
exit $rc
