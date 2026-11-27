#!/bin/bash
#SBATCH --job-name=fin_an
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --array=0-7
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_final/logs/%x-%A_%a.out
# Analytic S18 (sigma 2 mm and 5c = 5 mm correlated), F / P / L, own copy $PROJ/resume_final/code.  Out: out/analytic_2, out/analytic_5c.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/resume_final; CODE=$ROOT/code/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$ROOT/code:$CODE
T=${SLURM_ARRAY_TASK_ID}; N=8
for s in 2 5c; do python -u -m eval.final_analytic $ROOT/out/analytic_$s --sets S18 --sigma $s --shard $T --nshards $N; done
