#!/bin/bash
#SBATCH --job-name=madima_sam
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000,gpu_h100
#SBATCH --gpus=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=00:40:00
#SBATCH --nice=300
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/madima/logs/%x-%j.out
# madima: SAM 3 raw detections (all pipeline prompts) of the 40 Madima23 LiDAR views, one npz per view (foodscan.sam_replay format).  ONE GPU job.  env: CODE (deployed tree).
# sbatch --export=ALL scripts/bouchet/madima_sam.sbatch      (the replay -> masks -> matching steps run on CPU, eval.madima_sam masks / match)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export SAM3_WEIGHTS_SHA256=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e OMP_NUM_THREADS=2
export PYTHONPATH=$CODE:$CODE/pipeline
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
if [ -z "${CUDA_VISIBLE_DEVICES:-}" ]; then export CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-${SLURM_JOB_GPUS:-}}; fi
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
cd $CODE/pipeline
S0=$(date +%s)
python -u -m eval.madima_sam dump --rgb-dir $S/madima/sam_in --names $S/madima/sam_in/names.json --out $S/madima/sam_dump
RC=$?
echo "$(date -Is) madima_sam job ${SLURM_JOB_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s code=$(cat $CODE/COMMIT)" >> $S/madima/STATUS.md
