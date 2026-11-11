#!/bin/bash
#SBATCH --job-name=plan
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --array=0-7
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_plated/logs/%x-%A_%a.out
# Analytic S18 (sigma 2 mm and 5c) F / P / L through run_meal of the code copy $ROOT/$CODE.  Out: out/reg_$CODE/analytic_2, analytic_5c.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/resume_plated; CODEDIR=$ROOT/${CODE:?}/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODEDIR; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$ROOT/$CODE:$CODEDIR
T=${SLURM_ARRAY_TASK_ID}; N=8
for s in 2 5c; do python -u -m eval.final_analytic $ROOT/out/reg_$CODE/analytic_$s --sets S18 --sigma $s --shard $T --nshards $N; done
