#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --cpus-per-task=8
#SBATCH --gpus=1
#SBATCH --mem=48G
#SBATCH --time=08:00:00
#SBATCH --nice=300
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sp2/logs/%x-%j.out
# samprompt2 GPU job (ONE at a time; never gpu_h200).  env: CODE, MOD (python module, default eval.sp2_dump), ARGS.  submit: sbatch --partition=gpu_rtx6000,gpu_h100 --export=ALL sp2_gpu.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ARGS=${ARGS:?}; MOD=${MOD:-eval.sp2_dump}
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export SAM3_WEIGHTS_SHA256=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e OMP_NUM_THREADS=2
export PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
cd $CODE/pipeline
S0=$(date +%s)
eval "python -u -m $MOD $ARGS"
echo "$(date -Is) sp2 gpu $MOD job ${SLURM_JOB_ID:-} rc=$? wall $(( $(date +%s) - S0 ))s ARGS=$ARGS" >> $P/sp2/STATUS.md
