#!/bin/bash
#SBATCH --job-name=poolwide_sheet
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/logs/%x-%j.out
# texture stats + contact sheets for $TAG (thumbs must exist). env CODE, TAG
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
A=$S/poolwide/${TAG:?}
module load miniconda; source activate $P/envs/synth
python ${CODE:?}/scripts/bouchet/poolwide_sheet.py $A/assets_add33.jsonl $A/thumbs $A/sheet
