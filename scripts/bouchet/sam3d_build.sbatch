#!/bin/bash
#SBATCH --job-name=sam3d_build
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=4:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# Offline compile of pytorch3d (sources cloned by sam3d_install_login.sh). No network on compute nodes.
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
S=$HOME/scratch_cpsc4900/cpsc4900_njl36
export TMPDIR=$S/tmp PIP_CACHE_DIR=$S/pip_cache
module load miniconda
source activate $P/envs/sam3d
export CUDA_HOME=$CONDA_PREFIX FORCE_CUDA=1 TORCH_CUDA_ARCH_LIST="8.0;8.6;8.9;9.0" MAX_JOBS=12
pip install --no-build-isolation --no-deps --no-index $S/sam3d_git/pytorch3d
pip freeze > $P/envs/sam3d_freeze.txt
python -c "import torch,pytorch3d,kaolin;print(torch.__version__,torch.version.cuda,pytorch3d.__version__,kaolin.__version__)"
echo DONE
