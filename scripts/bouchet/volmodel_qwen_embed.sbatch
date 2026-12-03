#!/bin/bash
#SBATCH --job-name=volmodel_qemb
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/volmodel/logs/%x-%j.out
# M5(b), text half: frozen Qwen3-VL-8B language-tower embedding of each oracle name (text only, no generation, bf16 on CPU).  Export CODE, NAMES (json list), OUT (npz).
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=16
source $PROJ/envs/vlm/bin/activate
cd $CODE/pipeline; PYTHONPATH=. python -u -m eval.volmodel_qwen embed --names $NAMES --out $OUT
