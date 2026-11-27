#!/bin/bash
#SBATCH --job-name=s3dfig
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_s3dfuse/logs/%x-%A_%a.out
# Cross-section figures. FIGKEYS=<file with one key per line>, array index = line number (0-based). TOL / DEEP = the frozen fusion config.
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_s3dfuse; CODE=$ROOT/code/pipeline
module load miniconda; source activate $P/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$P/data/metafood3d/preview/pylib:$ROOT/code:$CODE
KEY=$(sed -n "$((${SLURM_ARRAY_TASK_ID:-0}+1))p" ${FIGKEYS:?})
python -u -m eval.s3dfuse_fig --keys "$KEY" --scans $P/data/metafood3d/e2e_scans/orbit --sam-root $P/data/sam3d_mf3d --gtmesh $ROOT/gtmesh/mf3d \
  --out $ROOT/out/figs --tol ${TOL:-1} ${DEEP:+--deep $DEEP}
