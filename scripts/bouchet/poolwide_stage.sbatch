#!/bin/bash
#SBATCH --job-name=poolwide_stage
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/logs/%x-%j.out
# poolwide step 1 (CPU): one pass over 3D_Mesh.tar.gz: all .obj (geometry) + the 33 extra objects in full. env CODE=<code dir>
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}
module load miniconda; source activate $P/envs/synth
cd $CODE/pipeline
python -m eval.poolwide_stage select --orbit $P/data/metafood3d/e2e_scans/orbit --out $S/poolwide/selection_33.json
python -m eval.poolwide_stage extract --tar $P/data/metafood3d/3D_Mesh.tar.gz --sel $S/poolwide/selection_33.json \
  --full-out $S/poolwide/add33/meshes --geom-out $S/poolwide/repair/geom --result $S/poolwide/stage_result.json
