#!/bin/bash
#SBATCH --job-name=mf3d_Bonly
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_devel,gpu_rtx6000
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# B stage only (SAM 3 on already-written VLM names in RES/names): mf3d_e2e_B.sbatch without the vLLM stage, for GPUs
# vLLM is not set up on. Usage: sbatch --export=ALL,SH=9,NS=10 scripts/bouchet/mf3d_e2e_Bonly.sbatch
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
module load miniconda CUDA/12.8.0; source activate $PROJ/envs/thesis
cd $PROJ/pipeline; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/pipeline
python -u -m eval.mf3d_e2e_run $PROJ/data/metafood3d/e2e_scans $PROJ/results/metafood3d/e2e/raw B --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --shard ${SH:-0} --nshards ${NS:-1}
