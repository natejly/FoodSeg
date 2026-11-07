#!/bin/bash
#SBATCH --job-name=sam3d_more30
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100
#SBATCH --exclude=a1127u05n01
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=3:00:00
#SBATCH --mail-type=END,FAIL
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# MORE frames per item for the frame-selection experiments: evenly spaced (build_views.py --even) over every candidate frame
# (item mask present, not on the border, no touching neighbour, elevation in range), then SAM 3D pm+mono on each.
# Writes data/sam3d_real_more/{views,sam3d_out}; existing data/sam3d_real is untouched. Re-runnable (SAM 3D skips existing outputs).
# Usage: sbatch sam3d_real_more.sbatch [n_per_item=12]
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
S=$HOME/scratch_cpsc4900/cpsc4900_njl36/real_alt/scans
N=${1:-30}
O=$P/data/sam3d_real_more30
for s in 20261017_213105_scan 20261017_212836_scan; do
  PYTHONPATH=$P/pipeline $P/envs/thesis/bin/python $P/pipeline/eval/sam3d_real/build_views.py \
    $S/$s $P/data/sam3d_real/$s.result.json $O/views --n $N --even --elev 5 88
done
PY=$P/envs/sam3d/bin/python
export PATH=$P/envs/sam3d/bin:$PATH CUDA_HOME=$P/envs/sam3d CONDA_PREFIX=$P/envs/sam3d LD_LIBRARY_PATH=$P/envs/sam3d/lib:$LD_LIBRARY_PATH
export TORCH_HOME=$P/checkpoints/torch_hub HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 PYTHONPATH=$P/pipeline/eval/sam3d_test
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
cd $P/src/sam-3d-objects
$PY $P/pipeline/eval/sam3d_test/run_sam3d.py $O/views $O/sam3d_out
