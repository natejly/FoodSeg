#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h200,gpu_h100,gpu_rtx6000
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --time=01:30:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/zoo/logs/%x-%j.out
# GPU stage of the model zoo (one job at a time).  env: CODE, ENVN (conda env under $P/envs), MOD, ARGS.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; MOD=${MOD:?}; ARGS=${ARGS:?}; ENVN=${ENVN:?}
module load miniconda CUDA/12.8.0 >/dev/null 2>&1; source activate $P/envs/$ENVN
export HF_HOME=$P/checkpoints/hf_cache TORCH_HOME=$P/checkpoints/torch_hub PYTHONPATH=$CODE:$CODE/pipeline:${EXTRA_PP:-}
cd $CODE/pipeline
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
S0=$(date +%s)
eval "python -u -m $MOD $ARGS"
echo "$(date -Is) zoo_gpu $MOD job ${SLURM_JOB_ID:-} rc=$? wall $(( $(date +%s) - S0 ))s" >> $P/zoo/STATUS.md
