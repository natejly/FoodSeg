#!/bin/bash
#SBATCH --job-name=poolwide_stage2
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/logs/%x-%j.out
# poolwide: stream the tar once more and extract ONLY the objects of SEL (full, with textures) into $S/poolwide/$TAG/meshes. env CODE, SEL, TAG
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; SEL=${SEL:?}; TAG=${TAG:?}
module load miniconda; source activate $P/envs/synth
cd $CODE/pipeline
python -m eval.poolwide_stage extract --tar $P/data/metafood3d/3D_Mesh.tar.gz --sel $SEL --full-out $S/poolwide/$TAG/meshes --result $S/poolwide/${TAG}_stage_result.json
