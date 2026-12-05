#!/bin/bash
#SBATCH --job-name=szp_job
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=02:00:00
#SBATCH --nice=500
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sizepolicy/logs/%x-%A_%a.out
# Generic CPU job of the size-policy track: env CODE (deployed tree) and CMD (a shell command run in $CODE/pipeline; $SLURM_ARRAY_TASK_ID, $P, $S, $OUT usable); the job exit code is the command's.
#   sbatch --export=ALL [--array=..] [--dependency=..] --job-name=szp_xxx $CODE/scripts/bouchet/szp_job.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; CMD=${CMD:?}; OUT=${OUT:-$S/sizepolicy/out}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT) SZP_COMMIT=$(cat $CODE/COMMIT)
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
S0=$(date +%s)
eval "$CMD"
RC=$?
echo "$(date -Is) szp_job ${SLURM_JOB_NAME:-} ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s cmd=[$(echo "$CMD" | cut -c1-160)]" >> $S/sizepolicy/STATUS.log
exit $RC
