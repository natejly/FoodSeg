#!/bin/bash
#SBATCH --job-name=nm_B
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu,gpu_h100,gpu_h200,gpu_b200
#SBATCH --constraint=gpu:l40s|gpu:a40|gpu:h100|gpu:h200
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=64G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Run B (names from CFG dir -> SAM 3 -> lift -> --volume auto -> mass) with the naming_v2 names. No VLM here (names are precomputed).
#   CFG=q8/crop_vote NSHARDS=16 sbatch --array=0-15 --export=ALL scripts/bouchet/mf3d_naming_B.sbatch
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$PROJ/pipeline_naming/pipeline
SCANS=$PROJ/data/metafood3d/e2e_scans; R=$PROJ/results/metafood3d/e2e/runs/naming_v2
CFG=${CFG:-q8/crop_vote}; VIEWS=$PROJ/data/metafood3d/e2e_scans_naming/${CFG//\//_}; RES=$R/raw_${CFG//\//_}
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
module load miniconda CUDA/12.8.0; source activate $PROJ/envs/thesis
mkdir -p $RES/names; for v in orbit top1; do ln -sfn $R/exp/$CFG/names/$v $RES/names/$v; done
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE
python -u -m eval.mf3d_e2e_run $SCANS $RES B --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --volume auto --view-root $VIEWS --names-from $R/exp/$CFG --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}
