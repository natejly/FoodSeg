#!/bin/bash
#SBATCH --job-name=mf3dp_pics
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:20:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/mf3dplate/logs/%x-%j.out
# MF3D plated pilot step 6 (CPU): env CODE, ROOT, EXTRA="s900000 s900003 s900007"
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ROOT=${ROOT:?}
module load miniconda; source activate $P/envs/thesis
python $CODE/scripts/bouchet/mf3dplate_pics.py --root $ROOT --out $ROOT/pics --extra-scenes ${EXTRA:-}
