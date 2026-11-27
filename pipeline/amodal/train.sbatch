#!/bin/bash
#SBATCH --job-name=amo_train
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu
#SBATCH --gpus=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=3:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
#   sbatch --export=ALL,RUN=run2,ARGS="--wnb 1" train.sbatch
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; A=$P/data/amodal_v3
module load miniconda; source activate $P/envs/thesis
nvidia-smi --query-gpu=name --format=csv,noheader; python -c "import torch;print(torch.__version__, torch.cuda.is_available())"
cd $P/amodal_code; export PYTHONPATH=$P/amodal_code
python -u -m amodal.train --data $A --out $A/$RUN $ARGS
