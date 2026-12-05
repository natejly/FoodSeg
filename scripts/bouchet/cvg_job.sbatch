#!/bin/bash
#SBATCH --job-name=cvg_job
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=02:00:00
#SBATCH --nice=500
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/covgap/logs/%x-%A_%a.out
# Generic CPU job of the covgap track: env TREE (the deployed tree the command runs in: $S/covgap/code_<sha8> for the subset builder, $S/voldial/code_387daffa for the done marker) and CMD (a shell command run in
# $TREE/pipeline; $P, $S usable); the job exit code is the command's.  CPU only.
#   sbatch --export=ALL [--dependency=..] --job-name=cvg_xxx $CVG/scripts/bouchet/cvg_job.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
TREE=${TREE:?}; CMD=${CMD:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$TREE:$TREE/pipeline
cd $TREE/pipeline
S0=$(date +%s)
eval "$CMD"
RC=$?
echo "$(date -Is) cvg_job ${SLURM_JOB_NAME:-} ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s tree=$(cat $TREE/COMMIT) cmd=[$(echo "$CMD" | cut -c1-160)]" >> $S/covgap/STATUS.log
exit $RC
