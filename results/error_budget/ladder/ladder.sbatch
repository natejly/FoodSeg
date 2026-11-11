#!/bin/bash
#SBATCH --job-name=ladder
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# usage: sbatch --array=0-9 --export=ALL,STAGE=runs,ARG=mf3d,NSHARDS=10 ladder.sbatch [extra args]   (STAGE meshes|nf|runs|hull; ARG mf3d|nv3d|nv3d_c|nv3d_d)
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_diag; OUT=$R/ladder
module load miniconda; source activate $P/envs/thesis
cd $R/pipeline; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONPATH=$R/pipeline:$P/data/metafood3d/preview/pylib PROJ=$P
python -u -m eval.errbudget_ladder $STAGE $ARG $OUT --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} "$@"
