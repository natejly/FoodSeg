#!/bin/bash
#SBATCH --job-name=mf3d_dd
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:30:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# MF3D e2e scans + the same drift generator as NV-3D drifted (eval.nv3d_drift, 4-21 mm RMS, seed = crc32(key)). Symlink views only -> $ROOT/data/mf3d_dd/orbit/<key>.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_pose2
module load miniconda; source activate $P/envs/thesis
cd $ROOT/pipeline; export PYTHONPATH=$ROOT/pipeline OMP_NUM_THREADS=1
python -u -m eval.nv3d_drift $P/data/metafood3d/e2e_scans $ROOT/data/mf3d_dd
