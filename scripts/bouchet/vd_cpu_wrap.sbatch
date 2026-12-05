#!/bin/bash
#SBATCH --job-name=vd_f9
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=03:00:00
#SBATCH --nice=1000
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/voldial/logs/%x-%A_%a.out
# Volume-dial cells run through a wrapper script (docs/VOL_DIAL.md A4, family F9: pipeline/tools/voldial_r2a_underside_run.py, which scales foodscan.volume.UNDERSIDE_K at run time).
# Same as vd_cpu.sbatch except that the python entry is $WRAP (a script outside the deployed tree) instead of `-m eval.voldial_run`.  CPU only.
#   env: CODE (deployed tree)  WRAP (wrapper script)  VD_UNDERSIDE_SCALE  CELLS  KNOBS  OUT  [DEADLINE minutes, default 150]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; WRAP=${WRAP:?}; CELLS=${CELLS:?}; KNOBS=${KNOBS:?}; OUT=${OUT:?}; DEADLINE=${DEADLINE:-150}; : "${VD_UNDERSIDE_SCALE:?}"
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT) VD_COMMIT=$(cat $CODE/COMMIT) KCAL_FALLBACK_CACHE=$OUT/kcal_cache.json
export VD_WORK=$S/voldial/work/${SLURM_JOB_ID:-0}_${SLURM_ARRAY_TASK_ID:-0}
export PYTHONPATH=$CODE:$CODE/pipeline
mkdir -p $OUT $VD_WORK; cd $CODE/pipeline
S0=$(date +%s)
python -u $WRAP cells --cells $CELLS --knobs $KNOBS --out $OUT --claim --retry-errors --shuffle-seed 0 --deadline-min $DEADLINE
RC=$?
rm -rf $VD_WORK
echo "$(date -Is) vd_f9 ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$RC scale=$VD_UNDERSIDE_SCALE wall $(( $(date +%s) - S0 ))s cells=$(basename $CELLS) code=$(cat $CODE/COMMIT)" >> $S/voldial/STATUS.log
exit $RC
