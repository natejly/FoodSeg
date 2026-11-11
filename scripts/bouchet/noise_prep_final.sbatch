#!/bin/bash
#SBATCH --job-name=nzprepF
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_noise/logs/%x-%j.out
# FRESH-seed scan sets for the one-shot final evaluation of the noise-robustness work (nobody has evaluated these seeds).
#   drift: salt 7001 (seed crc32(key#7001), same generator / target-RMS law as eval.nv3d_drift), noise: salt 8001 (eval.noise_add, verify2_noise model,
#   2 mm existing + added correlated noise to 5 mm total).  nv_f_* on all 105 NV-3D scans, mf_f_* on the 125 watertight MF3D scans (dev 62 + held-out 63).
#   nv_f_d / mf_f_d: drift;  *_d15: drift x1.5;  *_n5: noise only;  *_n5d: noise + drift.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/resume_noise; D=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/resume_noise/data
module load miniconda; source activate $PROJ/envs/thesis
cd $ROOT/code/pipeline; export PYTHONPATH=$ROOT/code/pipeline OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
NV=$PROJ/data/nv3d_e2e/scans; MF=$PROJ/data/metafood3d/e2e_scans
MF125=$(cat $ROOT/keys/mf_125.txt)
python -u -m eval.verify2_drift $NV $D/nv_f_d --salt 7001 --scale 1.0
python -u -m eval.verify2_drift $NV $D/nv_f_d15 --salt 7001 --scale 1.5
python -u -m eval.noise_add $NV $D/nv_f_n5 --sigma-mm 5 --existing-mm 2 --salt 8001
python -u -m eval.verify2_drift $D/nv_f_n5 $D/nv_f_n5d --salt 7001 --scale 1.0
python -u -m eval.verify2_drift $MF $D/mf_f_d --salt 7001 --scale 1.0 --keys "$MF125"
python -u -m eval.verify2_drift $MF $D/mf_f_d15 --salt 7001 --scale 1.5 --keys "$MF125"
python -u -m eval.noise_add $MF $D/mf_f_n5 --sigma-mm 5 --existing-mm 2 --salt 8001 --keys "$MF125"
python -u -m eval.verify2_drift $D/mf_f_n5 $D/mf_f_n5d --salt 7001 --scale 1.0
echo prep done
