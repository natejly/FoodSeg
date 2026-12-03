#!/bin/bash
#SBATCH --job-name=anat_off
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=02:00:00
# Offset diagnostic.  export CODE SCENES MANIFEST RUNS OUT before sbatch --export=ALL
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
module load miniconda >/dev/null 2>&1
source activate $P/envs/thesis
cd $CODE/pipeline
PYTHONPATH=. python ../scripts/bouchet/segb_anatomy_offset.py --scenes $SCENES --manifest $MANIFEST --runs $RUNS --out $OUT
