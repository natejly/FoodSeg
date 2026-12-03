#!/bin/bash
#SBATCH --job-name=corrfit_job
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/corrfit/logs/%x-%A_%a.out
# Generic CPU job of the corrfit task: export CODE (deployed tree) and CMD (the python -m eval.corrfit_* ... command line; $SLURM_ARRAY_TASK_ID / $SLURM_ARRAY_TASK_COUNT usable inside).
# sbatch --export=ALL [--array=0-5] [--job-name=realcheck_xxx] realcheck_job.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; CMD=${CMD:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
S0=$(date +%s)
eval "$CMD"
RC=$?
echo "$(date -Is) corrfit job ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s cmd=[$CMD]" >> $P/corrfit/STATUS.md
