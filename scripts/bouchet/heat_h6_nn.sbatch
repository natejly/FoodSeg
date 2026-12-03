#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/heat/logs/%x-%j_%a.out
# H6 neural cross-validation folds of the DEV pilot (CPU).  Array 0-7 = grouped CV folds.   env: CODE, PKLS ("single=... food=..."), OUT (dir for preds_dev_nn_f<i>.json), SEEDS (default 3)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; PKLS=${PKLS:?}; OUT=${OUT:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
S0=$(date +%s)
python -u -m eval.heat_h6_fit dev --pkl $PKLS --out $OUT/preds_dev_nn_f${SLURM_ARRAY_TASK_ID}.json --nn --fold ${SLURM_ARRAY_TASK_ID} --seeds ${SEEDS:-3}
echo "$(date -Is) heat h6 nn fold ${SLURM_ARRAY_TASK_ID} job ${SLURM_JOB_ID} rc=$? wall $(( $(date +%s) - S0 ))s" >> $P/heat/STATUS.md
