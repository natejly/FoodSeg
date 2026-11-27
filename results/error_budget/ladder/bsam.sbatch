#!/bin/bash
#SBATCH --job-name=ladder_B
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_devel,gpu_rtx6000
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# B-mode (SAM 3 masks + lift + auto carve, current code copy resume_diag) with ORACLE category names as SAM 3 prompts, MF3D 63 held-out keys, orbit.
#   sbatch --array=0-2 --export=ALL,NSHARDS=3 bsam.sbatch
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_diag; OUT=$R/ladder
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
cd $R/pipeline; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$R/pipeline
python -u -m eval.mf3d_e2e_run $P/data/metafood3d/e2e_scans $OUT/Boracle B --variants orbit --volume auto --keys "$(cat $OUT/keys_mf3d_heldout.txt)" \
  --names-from $OUT/bnames --view-root $OUT/bviews --shard ${SH:-${SLURM_ARRAY_TASK_ID:-0}} --nshards ${NSHARDS:-1}
