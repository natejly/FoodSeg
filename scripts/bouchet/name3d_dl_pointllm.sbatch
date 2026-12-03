#!/bin/bash
#SBATCH --job-name=name3d_dlp
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/name3d/logs/%x-%j.out
# name3d: PointLLM 7B v1.2 weights (pickled .bin: loaded later only with torch.load(weights_only=True)), own directory, hashes verified, nothing executed.  CPU.  env: CODE
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
: "${CODE:?}"
source $P/envs/vlm/bin/activate
export PYTHONPATH=$CODE/pipeline HF_HOME=$S/name3d/hf_home
cd $CODE/pipeline
python -m eval.name3d_download --repo RunsenXu/PointLLM_7B_v1.2 --out $S/name3d/models/pointllm_7b_v12 --allow "*.bin" "*.json" "tokenizer.model" "README.md"
rc=$?; echo "$(date -Is) dl RunsenXu/PointLLM_7B_v1.2 rc=$rc" | tee -a $S/name3d/STATUS.md
