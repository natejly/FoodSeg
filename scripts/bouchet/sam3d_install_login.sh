#!/bin/bash
# Compute nodes have no DNS, so all network installs run here (login node); compiles run in sam3d_build.sbatch.
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
S=$HOME/scratch_cpsc4900/cpsc4900_njl36
export CONDA_PKGS_DIRS=$S/conda_pkgs PIP_CACHE_DIR=$S/pip_cache TMPDIR=$S/tmp
mkdir -p $PIP_CACHE_DIR $TMPDIR $S/sam3d_git
module load miniconda
source activate $P/envs/sam3d
export CUDA_HOME=$CONDA_PREFIX
export PIP_EXTRA_INDEX_URL="https://download.pytorch.org/whl/cu121"
cd $S/sam3d_git
[ -d pytorch3d ] || { git clone -q https://github.com/facebookresearch/pytorch3d.git && git -C pytorch3d checkout -q 75ebeeaea0908c5527e7b1e305fbc7681382db47; }
[ -d gsplat ] || { git clone -q --recursive https://github.com/nerfstudio-project/gsplat.git && git -C gsplat checkout -q 2323de5905d5e90e035f792fe65bad0fedd413e7 && git -C gsplat submodule update --init --recursive -q; }
[ -d MoGe ] || { git clone -q https://github.com/microsoft/MoGe.git && git -C MoGe checkout -q a8c37341bc0325ca99b9d57981cc3bb2bd3e255b; }
cd $P/src/sam-3d-objects
# requirements minus git refs; torch pinned first
grep -v "git+" requirements.txt > $S/req_core.txt
pip install torch==2.5.1 torchvision==0.20.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cu121
pip install -r $S/req_core.txt
pip install -r requirements.dev.txt
pip install seaborn==0.13.2 gradio==5.49.0 "huggingface-hub[cli]<1.0" trimesh pyrender
pip install kaolin==0.17.0 -f https://nvidia-kaolin.s3.us-east-2.amazonaws.com/torch-2.5.1_cu121.html
pip install --no-deps -e . 
pip install --no-deps $S/sam3d_git/MoGe
pip install -r $S/sam3d_git/MoGe/requirements.txt || true
pip install ninja
pip install flash_attn==2.8.3 --no-build-isolation || echo "FLASH_ATTN FAILED"
./patching/hydra
echo LOGIN_DONE
