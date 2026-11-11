#!/bin/bash
#SBATCH --job-name=nzpose
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_noise/logs/%x-%A_%a.out
# Pose-error instrument.  SC = scan root   GT = undrifted root with the true poses   OUT = out dir under resume_noise/out   CFG   KW = JSON   KEYSFILE   NSHARDS (array)
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/resume_noise; CODE=${CODEDIR:-$ROOT/code}/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:${CODEDIR:-$ROOT/code}:$CODE
KW=${KW:-"{}"}
python -u -m eval.noise_pose ${SC:?} ${GT:?} $ROOT/out/${OUT:?} ${CFG:?} "$KW" --keys-file "${KEYSFILE:-}" --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} ${XTRA:-}
