#!/bin/bash
#SBATCH --job-name=sam3d_real
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100
#SBATCH --exclude=a1127u05n01
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=2:00:00
#SBATCH --mail-type=END,FAIL
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# SAM 3D Objects on real iPad-scan item views (data/sam3d_real/views from pipeline/eval/sam3d_real/build_views.py),
# with the LiDAR pointmap (pm) and SAM 3D's own MoGe depth (mono); then CPU analysis per scan -> results/sam3d_real/<scan>.
# Usage: sbatch sam3d_real.sbatch [limit]
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
S=$HOME/scratch_cpsc4900/cpsc4900_njl36/real_alt/scans
PY=$P/envs/sam3d/bin/python
export PATH=$P/envs/sam3d/bin:$PATH CUDA_HOME=$P/envs/sam3d CONDA_PREFIX=$P/envs/sam3d LD_LIBRARY_PATH=$P/envs/sam3d/lib:$LD_LIBRARY_PATH
export TORCH_HOME=$P/checkpoints/torch_hub HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 PYTHONPATH=$P/pipeline/eval/sam3d_test
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
cd $P/src/sam-3d-objects
$PY $P/pipeline/eval/sam3d_test/run_sam3d.py $P/data/sam3d_real/views $P/data/sam3d_real/sam3d_out --limit ${1:-0}
for s in 20261017_213105_scan 20261017_212836_scan; do
  PYTHONPATH=$P/pipeline:$P/pipeline/eval/sam3d_test $P/envs/thesis/bin/python $P/pipeline/eval/sam3d_real/analyze_real.py \
    $S/$s $P/data/sam3d_real/views $P/data/sam3d_real/sam3d_out $P/results/sam3d_real/$s
done
