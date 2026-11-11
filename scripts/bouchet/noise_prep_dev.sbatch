#!/bin/bash
#SBATCH --job-name=nzprep
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_noise/logs/%x-%j.out
# Dev-pool scan sets for the noise-robustness work (own dir; sources are read-only).  Output on scratch (symlink views).
#   nv_d15  : NV-3D, original drift seed (salt 0) x1.5      mf_d15 : MF3D dev, same
#   mf_n5   : MF3D dev + added correlated noise to 5 mm total (verify2_noise model, salt 0);  mf_n5_dd : + original drift (salt 0)
# Existing (verifier / earlier) sets reused as they are: nvd = scans_dd, nv_n5, nv_n5_dd (verify2), mf3dd = resume_pose2/data/mf3d_dd.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/resume_noise; D=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/resume_noise/data
module load miniconda; source activate $PROJ/envs/thesis
cd $ROOT/code/pipeline; export PYTHONPATH=$ROOT/code/pipeline OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
NV=$PROJ/data/nv3d_e2e/scans; MF=$PROJ/data/metafood3d/e2e_scans
MFDEV=$(cat $PROJ/resume_final/devA/keys_mf3d_dev.txt); NVDEV=$(cat $PROJ/resume_final/devA/keys_nvd_dev.txt)
mkdir -p $D
python -u -m eval.verify2_drift $NV $D/nv_d15 --salt 0 --scale 1.5 --keys "$NVDEV"
python -u -m eval.verify2_drift $MF $D/mf_d15 --salt 0 --scale 1.5 --keys "$MFDEV"
python -u -m eval.noise_add $MF $D/mf_n5 --sigma-mm 5 --existing-mm 2 --salt 0 --keys "$MFDEV"
python -u -m eval.verify2_drift $D/mf_n5 $D/mf_n5_dd --salt 0 --scale 1.0
echo prep done
