#!/bin/bash
#SBATCH --job-name=spgpu
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=48G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_samprompt/logs/%x-%A_%a.out
# Generic GPU step of the SAM prompting study:  MOD=<eval module>  ARGS="<its arguments>"   (work-stealing modules take any array size)
#   sbatch --array=0-1 --export=ALL,MOD=eval.samlift_dump,ARGS="--out $D --list $R/lists/ctrain.txt --deadline-min 150" scripts/bouchet/samprompt_gpu.sbatch
# SAM 3 weights: shared hf_cache (gated); Qwen2-VL-2B: resume_samprompt/hf/hub (QWEN_CACHE); extra python libs (transformers) under resume_samprompt/pylib.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_samprompt; CODE=$R/code
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
export HF_HOME=$P/checkpoints/hf_cache QWEN_CACHE=$R/hf/hub      # SAM 3 weights (gated, login token) live in the shared cache; Qwen2-VL in resume_samprompt/hf
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
cd $CODE/pipeline
export OMP_NUM_THREADS=4 PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve:$R/pylib
eval "python -u -m ${MOD:?} ${ARGS:-}"
