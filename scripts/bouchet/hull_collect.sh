#!/bin/bash
# collect resume_hull outputs into out/csv (login node, light)
set -e
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
module load miniconda
source activate $PROJ/envs/thesis
cd $PROJ/resume_hull/pipeline
export PYTHONPATH=$PROJ/resume_hull/pipeline:$PROJ/resume_hull
python -m eval.hull_collect ../out ../out/csv "$@"
