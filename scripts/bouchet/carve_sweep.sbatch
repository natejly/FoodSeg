#!/bin/bash
#SBATCH --job-name=csweep
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; G=$P/resume_gate
module load miniconda; source activate $P/envs/thesis
cd $G/pipeline; export PYTHONPATH=$G/pipeline OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -u -m eval.carve_sweep $SWSC $G/sweep/${TAG:?} --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}
