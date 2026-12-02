#!/bin/bash
#SBATCH --job-name=mf3dp_extract
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/mf3dplate/logs/%x-%j.out
# MF3D plated pilot step 1 (CPU): select objects from the e2e_scans gt.json files, stream the tar once, extract only those.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
module load miniconda; source activate $P/envs/thesis
python $P/mf3dplate/scripts/mf3dplate_select_extract.py --orbit $P/data/metafood3d/e2e_scans/orbit \
  --tar $P/data/metafood3d/3D_Mesh.tar.gz --out $S/mf3dplate/meshes --selection $P/mf3dplate/selection.json
