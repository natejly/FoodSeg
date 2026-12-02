#!/bin/bash
#SBATCH --job-name=mf3dp_validate
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/mf3dplate/logs/%x-%j.out
# MF3D plated pilot step 5 (CPU): env CODE, ROOT (scene root with specs/ and scans/), OUT (validation json)
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ROOT=${ROOT:?}; OUT=${OUT:?}
module load miniconda; source activate $P/envs/thesis
export PYTHONPATH=$CODE/pipeline
cd $CODE/pipeline
python $CODE/scripts/bouchet/mf3dplate_validate.py --root $ROOT --assets $P/mf3dplate/assets_mf3d.jsonl --out $OUT
