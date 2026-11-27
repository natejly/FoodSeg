#!/bin/bash
#SBATCH --job-name=mf3d_rdiag
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_devel,gpu_rtx6000,gpu_h100
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# SAM 3 raw-score diagnosis of the failing B scans. KEYS=@file with KEY:VARIANT lines.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=$PROJ/pipeline_mf3d_robust
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
module load miniconda CUDA/12.8.0; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE
mkdir -p $PROJ/results/metafood3d/e2e/runs/robust_diag
python -u -m eval.mf3d_robust_diag $PROJ/data/metafood3d/e2e_scans $PROJ/results/metafood3d/e2e/runs/robust_diag/diag.json ${KEYS:?}
