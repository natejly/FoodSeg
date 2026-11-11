#!/bin/bash
#SBATCH --job-name=s3dpy
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_s3dfuse/logs/%x-%j.out
# Run one of my python scripts from the s3dfuse snapshot:  sbatch scripts/bouchet/s3dfuse_synth_py.sbatch eval/s3dfuse_synth_check.py v4 s001000:1
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_s3dfuse
module load miniconda; source activate $P/envs/thesis
cd $ROOT/code/pipeline; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -u "$@"
