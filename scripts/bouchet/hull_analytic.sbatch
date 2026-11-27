#!/bin/bash
#SBATCH --job-name=hullana
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --array=0-7
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_hull/logs/%x-%A_%a.out
# Procedural + stock analytic shapes (eval.hull_analytic).  VARIANTS (default: default,dAC,dC), SIGMA (default 2; 5c = correlated), SETS (default F,H,S18), OUTD (default analytic)
#   sbatch --export=ALL,VARIANTS=default,dAC,dC scripts/bouchet/hull_analytic.sbatch
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$PROJ/resume_hull
module load miniconda; source activate $PROJ/envs/thesis
cd $R/pipeline; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$R:$R/pipeline
EX=${EXTRA:-'{}'}
python -u -m eval.hull_analytic $R/out/${OUTD:-analytic} --sets ${SETS:-F,H,S18} --variants ${VARIANTS:-default,dAC,dC} --sigma ${SIGMA:-2} --extra "$EX" --shard ${SLURM_ARRAY_TASK_ID} --nshards 8
