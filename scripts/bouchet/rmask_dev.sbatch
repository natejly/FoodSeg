#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=01:30:00
#SBATCH --job-name=rmask_dev
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/realmask/logs/%x-%A_%a.out
# MAIN/realmask: DEV plate scenes, GT masks, live vs stored volume-path conditions (eval.rmask_dev), one scan per array task.  env: CODE  ROOT  LIST
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ROOT=${ROOT:?}; LIST=${LIST:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline TMPDIR=${TMPDIR:-/tmp}
cd $CODE/pipeline
python -u -m eval.rmask_dev run --list $LIST --index $SLURM_ARRAY_TASK_ID --out $ROOT/${OUTDIR:-dev_vp} --tmp $TMPDIR ${VARIANTS:+--variants $VARIANTS}
