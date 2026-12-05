#!/bin/bash
#SBATCH --job-name=cvg_run
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=05:00:00
#SBATCH --nice=1000
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/covgap/logs/%x-%A_%a.out
# Covgap cells (eval.voldial_run cells of the UNMODIFIED round-2b tree $RUN = $S/voldial/code_387daffa), one array task = a work-stealing worker over a cells file: a cell is claimed by mkdir before it runs, a cell whose
# JSON exists is skipped, --retry-errors re-runs error cells, the worker stops claiming after DEADLINE minutes.  Same settings as scripts/bouchet/vd_cpu.sbatch (single-threaded BLAS: the bit-reproducibility
# condition of docs/SURFACE_BIAS.md section 8).  CPU only.   env: RUN (run tree)  CELLS  KNOBS  OUT (output root)  [DEADLINE minutes, default 270]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
RUN=${RUN:?}; CELLS=${CELLS:?}; KNOBS=${KNOBS:?}; OUT=${OUT:?}; DEADLINE=${DEADLINE:-270}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 SAM3_LORA_COMMIT=$(cat $RUN/COMMIT) VD_COMMIT=$(cat $RUN/COMMIT) KCAL_FALLBACK_CACHE=$OUT/kcal_cache.json
export VD_WORK=$S/covgap/work/${SLURM_JOB_ID:-0}_${SLURM_ARRAY_TASK_ID:-0}
export PYTHONPATH=$RUN:$RUN/pipeline
mkdir -p $OUT $VD_WORK; cd $RUN/pipeline
S0=$(date +%s)
python -u -m eval.voldial_run cells --cells $CELLS --knobs $KNOBS --out $OUT --claim --retry-errors --shuffle-seed 0 --deadline-min $DEADLINE
RC=$?
rm -rf $VD_WORK
echo "$(date -Is) cvg_run ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s cells=$(basename $CELLS) run_tree=$(cat $RUN/COMMIT)" >> $S/covgap/STATUS.log
exit $RC
