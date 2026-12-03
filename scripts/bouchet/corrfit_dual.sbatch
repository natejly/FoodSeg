#!/bin/bash
#SBATCH --job-name=corrfit_dual
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=06:00:00
#SBATCH --array=0-7
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/corrfit/logs/%x-%A_%a.out
# corrfit stage 1: adopted volume stage (learned correction OFF), GT instance masks + oracle names, per-item feature files for every accepted nightgen scene.
# Resumable work stealing: scenes with an existing output JSON are skipped, a scene is claimed by mkdir before it runs.  Do not sbatch this directly: use scripts/bouchet/corrfit_dual.sbatch via sbatch --export=ALL
# (it regenerates the scene list from the manifest and clears stale claims).  env: CODE (deployed tree), LIST, OUT, OPTS (extra eval.corrfit_dual_run CLI, e.g. "--poses gt --depth clean").
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; LIST=${LIST:-$S/corrfit/lists/scenes.txt}; OUT=${OUT:-$S/corrfit/out}; OPTS=${OPTS:-}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export PYTHONPATH=$CODE:$CODE/pipeline
mkdir -p $OUT; cd $CODE/pipeline
S0=$(date +%s)
python -u -m eval.corrfit_dual_run --list $LIST --out $OUT --claim --retry-errors --shuffle-seed 0 --deadline-min 330 $OPTS
RC=$?
echo "$(date -Is) corrfit_dual job ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s opts=[$OPTS] code=$(cat $CODE/COMMIT)" >> $P/corrfit/STATUS.md
