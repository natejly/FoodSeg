#!/bin/bash
#SBATCH --job-name=vd_run
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=05:00:00
#SBATCH --nice=1000
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/voldial/logs/%x-%A_%a.out
# Volume-dial cells (eval.voldial_run cells), one array task = a work-stealing worker over a cells file (docs/VOL_DIAL.md 0.3): a cell is claimed by mkdir before it runs, a cell whose JSON exists is skipped,
# `--retry-errors` re-runs error cells, the worker stops claiming after DEADLINE minutes.  Single-threaded BLAS (the bit-reproducibility condition, docs/SURFACE_BIAS.md section 8).  CPU only.
#   env: CODE (deployed tree)  CELLS (cells file)  KNOBS (knobs file)  OUT (output root)  [DEADLINE minutes, default 270]  [OPTS extra eval.voldial_run cells options, e.g. --force-all --allow-test FILE]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; CELLS=${CELLS:?}; KNOBS=${KNOBS:?}; OUT=${OUT:?}; DEADLINE=${DEADLINE:-270}; OPTS=${OPTS:-}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT) VD_COMMIT=$(cat $CODE/COMMIT) KCAL_FALLBACK_CACHE=$OUT/kcal_cache.json
export VD_WORK=$S/voldial/work/${SLURM_JOB_ID:-0}_${SLURM_ARRAY_TASK_ID:-0}
export PYTHONPATH=$CODE:$CODE/pipeline
mkdir -p $OUT $VD_WORK; cd $CODE/pipeline
S0=$(date +%s)
python -u -m eval.voldial_run cells --cells $CELLS --knobs $KNOBS --out $OUT --claim --retry-errors --shuffle-seed 0 --deadline-min $DEADLINE $OPTS
RC=$?
rm -rf $VD_WORK
echo "$(date -Is) vd_run ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s cells=$(basename $CELLS) code=$(cat $CODE/COMMIT)" >> $S/voldial/STATUS.log
exit $RC
