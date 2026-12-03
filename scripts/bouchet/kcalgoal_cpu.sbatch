#!/bin/bash
#SBATCH --job-name=kcalgoal_cpu
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/kcalgoal/logs/%x-%j.out
# Generic CPU job for the kcalgoal baseline: runs `python -m $MODULE $ARGS` from $CODE/pipeline (thesis env).
#   export CODE MODULE ARGS; sbatch --export=ALL scripts/bouchet/kcalgoal_cpu.sbatch
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
module load miniconda; source activate $P/envs/thesis
cd $CODE/pipeline
export PYTHONPATH=$CODE/pipeline OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -u -m $MODULE $ARGS
