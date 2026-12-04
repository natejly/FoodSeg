#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=03:00:00
#SBATCH --job-name=rmask_cpu
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/realmask/logs/%x-%A_%a.out
# MAIN/realmask: one (cell, scan) per array task (eval.rmask_run cell), CPU only.  env: CODE  ROOT  LIST (lines "CELL SCAN_NAME")
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ROOT=${ROOT:?}; LIST=${LIST:?}
LINE=$(sed -n "$((SLURM_ARRAY_TASK_ID + 1))p" "$LIST"); set -- $LINE
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline RMASK_DUMP2=$ROOT/dump2 TMPDIR=${TMPDIR:-/tmp}
cd $CODE/pipeline; S0=$(date +%s)
python -u -m eval.rmask_run cell "$1" "$2" --root $ROOT
rc=$?
echo "$(date -Is) rmask_cpu ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-0} $1 $2 rc=$rc wall $(( $(date +%s) - S0 ))s" >> $ROOT/STATUS.md
exit $rc
