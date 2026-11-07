#!/bin/bash
#SBATCH --job-name=sam3d_env
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=8:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# Official SAM 3D Objects install (doc/setup.md) into envs/sam3d. CPU node: CUDA ext. are
# built with FORCE_CUDA + explicit arch list (A100/A40/L40S/H100/H200; torch 2.5.1+cu121 has no Blackwell).
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
S=$HOME/scratch_cpsc4900/cpsc4900_njl36
export CONDA_PKGS_DIRS=$S/conda_pkgs PIP_CACHE_DIR=$S/pip_cache TMPDIR=$S/tmp
mkdir -p $CONDA_PKGS_DIRS $PIP_CACHE_DIR $TMPDIR
module load miniconda
cd $P/src/sam-3d-objects
[ -d $P/envs/sam3d ] || conda env create -y -p $P/envs/sam3d -f environments/default.yml
source activate $P/envs/sam3d
export CUDA_HOME=$CONDA_PREFIX FORCE_CUDA=1 TORCH_CUDA_ARCH_LIST="8.0;8.6;8.9;9.0" MAX_JOBS=12
export PIP_EXTRA_INDEX_URL="https://download.pytorch.org/whl/cu121"
pip install -e '.[dev]'
pip install -e '.[p3d]'
export PIP_FIND_LINKS="https://nvidia-kaolin.s3.us-east-2.amazonaws.com/torch-2.5.1_cu121.html"
pip install -e '.[inference]'
./patching/hydra
pip install 'huggingface-hub[cli]<1.0' trimesh pyrender openpyxl
pip freeze > $P/envs/sam3d_freeze.txt
python -c "import torch,pytorch3d,kaolin;print(torch.__version__,torch.version.cuda,pytorch3d.__version__,kaolin.__version__)"
echo DONE
