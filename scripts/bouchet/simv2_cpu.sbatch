#!/bin/bash
#SBATCH --job-name=simv2_cpu
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --nice=300
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/simv2/logs/%x-%j.out
# usage: sbatch --export=ALL (env CMD="python -m ...")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
module load miniconda; source activate $P/envs/thesis
export PYTHONPATH=${CODE:-$S/simv2/code}/pipeline OMP_NUM_THREADS=4
cd ${CODE:-$S/simv2/code}/pipeline
eval "$CMD"
