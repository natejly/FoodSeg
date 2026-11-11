#!/bin/bash
#SBATCH --job-name=fl_nvm
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=01:30:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_diag/floor/logs/%x-%A.out
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$PROJ/resume_diag
module load miniconda; source activate $PROJ/envs/thesis
cd $R/pipeline; export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$R:$R/pipeline
python -u -m eval.errbudget_floor_nvmesh $PROJ/data/synth/assets_nv.jsonl $R/floor/nv3d_mesh_audit.csv
