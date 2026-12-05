#!/bin/bash
#SBATCH --job-name=szp_run
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=05:00:00
#SBATCH --nice=1000
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sizepolicy/logs/%x-%A_%a.out
# Size-policy dual-estimator rows (eval.szp_run), one array task = a work-stealing worker over a cells file (docs/SIZE_POLICY.md section 0.2): a cell is claimed by mkdir before it runs,
# a cell whose JSON exists is skipped, `--retry-errors` re-runs error cells, the worker stops claiming after DEADLINE minutes.  Single-threaded BLAS (the bit-reproducibility condition of the sealed run).
#   env: CODE (deployed tree)  CELLS (cells file)  OUT (output root, default $S/sizepolicy/out)  [ENTRY auto|meal|main]  [DEADLINE minutes, default 270]  [OPTS extra eval.szp_run options]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; CELLS=${CELLS:?}; OUT=${OUT:-$S/sizepolicy/out}; ENTRY=${ENTRY:-auto}; DEADLINE=${DEADLINE:-270}; OPTS=${OPTS:-}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT) SZP_COMMIT=$(cat $CODE/COMMIT) KCAL_FALLBACK_CACHE=$OUT/kcal_cache.json
export SZP_WORK=$S/sizepolicy/work/${SLURM_JOB_ID:-0}_${SLURM_ARRAY_TASK_ID:-0}
export PYTHONPATH=$CODE:$CODE/pipeline
mkdir -p $OUT $SZP_WORK; cd $CODE/pipeline
S0=$(date +%s)
python -u -m eval.szp_run --cells $CELLS --out $OUT --entry $ENTRY --claim --retry-errors --shuffle-seed 0 --deadline-min $DEADLINE $OPTS
RC=$?
rm -rf $SZP_WORK
echo "$(date -Is) szp_run ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s cells=$(basename $CELLS) entry=$ENTRY code=$(cat $CODE/COMMIT)" >> $S/sizepolicy/STATUS.log
exit $RC
