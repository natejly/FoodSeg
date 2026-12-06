#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=40G
#SBATCH --time=06:00:00
#SBATCH --job-name=rs_ss_cpu
#SBATCH --nice=2000
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/realsession_a11/logs/%x-%A_%a.out
# CPU stages of the A11 read-outs (track MAIN/realsession A11; never a GPU): env CODE (the deployed tree, scripts/bouchet/rs_ss_deploy.sh) and CMD (a shell command run in $CODE/pipeline; $SLURM_ARRAY_TASK_ID and
# $SLURM_ARRAY_TASK_COUNT usable).  The job's exit code is the command's.  Single-threaded BLAS (the bit-reproducibility condition of the harness).  Environment $P/envs/thesis (open3d and trimesh).
#   export CODE=... CMD='...'; sbatch --export=ALL [--array=..] [--dependency=..] --job-name=rs_ss_xxx [--mem=..] $CODE/scripts/bouchet/rs_ss_cpu.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; CMD=${CMD:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
unset OPENAI_BASE_URL
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT) VD_COMMIT=$(cat $CODE/COMMIT) P=$P S=$S
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
S0=$(date +%s)
eval "$CMD"
RC=$?
echo "$(date -Is) rs_ss_cpu ${SLURM_JOB_NAME:-} ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s cmd=[$(echo "$CMD" | cut -c1-200)]" >> $S/realsession_a11/STATUS.log
exit $RC
