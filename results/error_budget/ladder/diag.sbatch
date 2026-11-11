#!/bin/bash
#SBATCH --job-name=ladder_diag
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# usage: sbatch --export=ALL,BENCH=mf3d,KEYS=k1,k2,... diag.sbatch   -> $R/ladder/diag/<bench>/<key>.{png,json}
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_diag; OUT=$R/ladder
module load miniconda; source activate $P/envs/thesis
cd $R/pipeline; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$R/pipeline:$P/data/metafood3d/preview/pylib PROJ=$P
python -u -m eval.errbudget_ladder_diag $OUT $BENCH "$(echo "$KEYS" | tr ';' ',')"     # KEYS separated by ';' (a comma would split --export)
