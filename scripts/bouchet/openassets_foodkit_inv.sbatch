#!/bin/bash
#SBATCH -J oa_foodkit_inv
#SBATCH -p day
#SBATCH -c 2
#SBATCH --mem=8G
#SBATCH -t 01:00:00
#SBATCH --nice=300
#SBATCH -o /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/openassets/logs/foodkit_inv_%j.log
set -u
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
cd ${CODE_DIR:-$S/openassets/code}/pipeline
set -e
$P/envs/synth/bin/python -m eval.openassets_foodkit --root $S/realval/foodkit
echo "- $(date -Is) foodkit inventory written: $S/realval/foodkit/INVENTORY.md (+ inventory.json, density_check.json)" >> $S/openassets/STATUS.md
