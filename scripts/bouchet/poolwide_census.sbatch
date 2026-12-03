#!/bin/bash
#SBATCH --job-name=poolwide_census
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=16
#SBATCH --mem=90G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/logs/%x-%j.out
# poolwide: weld / closedness / volume census of all 637 staged objects + welded working meshes. env CODE=<code dir>
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}
module load miniconda; source activate $P/envs/synth
cd $CODE/pipeline
python -m eval.poolwide_census --geom $S/poolwide/repair/geom --out $S/poolwide/repair/census.jsonl --work $S/poolwide/repair/work --workers 16
