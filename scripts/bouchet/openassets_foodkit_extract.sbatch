#!/bin/bash
#SBATCH -J oa_foodkit_x
#SBATCH -p day
#SBATCH -c 1
#SBATCH --mem=4G
#SBATCH -t 04:00:00
#SBATCH --nice=300
#SBATCH -o /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/openassets/logs/foodkit_x_%j.log
# Extract the (md5-verified) Foodkit zip into its own empty directory. Untrusted: nothing inside is executed or imported.
set -eu
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
cd ${CODE_DIR:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/openassets/code}/pipeline
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
D=$S/realval/foodkit
mkdir -p $D/extracted

$P/envs/synth/bin/python -m eval.openassets_unzip $D/download/FoodKit_dataset.zip $D/extracted --report $D/zip_check.json
find $D/extracted -type f | wc -l
du -sh $D/extracted
echo "- $(date -Is) foodkit extracted to $D/extracted" >> $S/openassets/STATUS.md
