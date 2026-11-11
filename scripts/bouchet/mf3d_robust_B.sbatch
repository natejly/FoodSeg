#!/bin/bash
#SBATCH --job-name=mf3d_robB
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000,gpu_h100,gpu_h200,gpu_devel
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# SAM 3 + lift + volume/mass (B, new run_meal fallbacks) on VLM names already in RES/names (mf3d_robust.sbatch STAGE=names).
#   NSHARDS=8 sbatch --array=0-7 --export=ALL,NSHARDS=8,RES=<.../runs/robust_v1/raw> scripts/bouchet/mf3d_robust_B.sbatch [--pairs FILE | --variants ..]
# Code is the separate copy $PROJ/pipeline_mf3d_robust (scripts/bouchet/mf3d_robust_sync.sh); never sync.sh.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$PROJ/pipeline_mf3d_robust
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
module load miniconda CUDA/12.8.0; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE
python -u -m eval.mf3d_e2e_run $PROJ/data/metafood3d/e2e_scans ${RES:?} B --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} "$@"
