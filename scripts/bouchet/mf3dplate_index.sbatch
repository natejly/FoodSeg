#!/bin/bash
#SBATCH --job-name=mf3dp_index
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/mf3dplate/logs/%x-%j.out
# MF3D plated pilot step 2 (CPU): asset index through synth.assets. env UP=Z|Y (default Z), CODE=<code dir>
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}
module load miniconda; source activate $P/envs/synth
export PYTHONPATH=$CODE/pipeline
cd $CODE/pipeline
python $CODE/scripts/bouchet/mf3dplate_index.py --meshes $S/mf3dplate/meshes --xlsx $P/data/metafood3d/complete_dataset_nutrition_v2.xlsx \
  --selection $P/mf3dplate/selection.json --out $P/mf3dplate/assets_mf3d.jsonl --up-axis ${UP:-Z}
