#!/bin/bash
#SBATCH --job-name=s3f_cpu
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=04:00:00
#SBATCH --nice=500
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/s3dfit/logs/%x-%A_%a.out
# CPU job of track MAIN/s3dfit (docs/S3D_FIT.md), modelled on scripts/bouchet/s3e_cpu.sbatch: env CODE (a deployed tree, scripts/bouchet/s3f_deploy_*.sh) and CMD (a shell command run in $CODE/pipeline;
# $SLURM_ARRAY_TASK_ID, $SLURM_ARRAY_TASK_COUNT, $P, $S usable); the job exit code is the command's.  Single-threaded BLAS (the bit-reproducibility condition of the harness).  Writes under $S/s3dfit only.
#   sbatch --export=ALL [--array=..] [--dependency=..] --job-name=s3f_xxx $CODE/scripts/bouchet/s3f_cpu.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; CMD=${CMD:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT) VD_COMMIT=$(cat $CODE/COMMIT)
export VD_WORK=$S/s3dfit/work/${SLURM_JOB_ID:-0}_${SLURM_ARRAY_TASK_ID:-0}
export PYTHONPATH=$CODE:$CODE/pipeline
mkdir -p $VD_WORK; cd $CODE/pipeline
S0=$(date +%s)
eval "$CMD"
RC=$?
rm -rf $VD_WORK
echo "$(date -Is) s3f_cpu ${SLURM_JOB_NAME:-} ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s cmd=[$(echo "$CMD" | cut -c1-200)]" >> $S/s3dfit/STATUS.log
exit $RC
