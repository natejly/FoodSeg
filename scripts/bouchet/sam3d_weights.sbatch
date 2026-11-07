#!/bin/bash
#SBATCH --job-name=sam3d_wts
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=3:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
export HF_HOME=$P/checkpoints/hf_cache HF_TOKEN_PATH=~/.cache/huggingface/token
$P/envs/thesis/bin/python - <<PY
from huggingface_hub import snapshot_download
p = snapshot_download("facebook/sam-3d-objects", max_workers=1)
print(p)
PY
