#!/bin/bash
#SBATCH --job-name=sam3d_test
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100
#SBATCH --exclude=a1127u05n01
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=4:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# Usage: sbatch sam3d_test.sbatch check | run [limit]
#  check: import check + official demo.  run: run_sam3d.py on all views, then analyze.py (CPU thesis env) -> results/sam3d/first_test
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
PY=$P/envs/sam3d/bin/python
export PATH=$P/envs/sam3d/bin:$PATH CUDA_HOME=$P/envs/sam3d CONDA_PREFIX=$P/envs/sam3d LD_LIBRARY_PATH=$P/envs/sam3d/lib:$LD_LIBRARY_PATH
export TORCH_HOME=$P/checkpoints/torch_hub HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 PYTHONPATH=$P/pipeline/eval/sam3d_test
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
cd $P/src/sam-3d-objects
R=$P/results/sam3d/first_test; mkdir -p $R
if [ "$1" = check ]; then
  $PY -c "import torch,pytorch3d,kaolin,moge;print(torch.__version__,torch.cuda.is_available(),torch.cuda.get_device_name(0),pytorch3d.__version__)
import sys;sys.path.append('notebook');from inference import Inference;import sam3d_objects;print('sam3d import ok')"
  $PY demo.py 2>&1 | tail -n 30
  ls -la splat.ply && cp splat.ply $R/demo_splat.ply && touch $R/demo_done
  exit 0
fi
$PY $P/pipeline/eval/sam3d_test/run_sam3d.py $P/data/sam3d_test/views $P/data/sam3d_test/sam3d_out --limit ${2:-0}
PYTHONPATH=$P/pipeline:$P/pipeline/eval/sam3d_test $P/envs/thesis/bin/python $P/pipeline/eval/sam3d_test/analyze.py \
  $P/data/sam3d_test/views $P/data/sam3d_test/sam3d_out $P/data/sam3d_test/assets $R
