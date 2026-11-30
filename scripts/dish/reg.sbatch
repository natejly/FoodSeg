#!/bin/bash
#SBATCH --job-name=dishreg
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=05:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_dishsub/logs/%x-%A_%a.out
# Single-item regression guard (as resume_plated/plated_reg.sbatch): final no-flag run_meal vs + --dish-subtract.  Env: CODE (dir under resume_dishsub), SET (mf3d|nvc), CFG (F|D), NSHARDS
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/resume_dishsub; CODEDIR=$ROOT/${CODE:?}/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODEDIR; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$ROOT/$CODE:$CODEDIR
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
case ${SET:?} in mf3d) SC=$PROJ/data/metafood3d/e2e_scans;; nvc) SC=$PROJ/data/nv3d_e2e/scans;; esac
O=$ROOT/out/reg/$SET/${CFG:?}; FL=""; [ "$CFG" = D ] && FL="--dish-subtract"
python -u -m eval.mf3d_e2e_run $SC $O A --variants orbit --volume auto $FL --view-root $ROOT/out/reg/$SET/views_$CFG --shard $T --nshards $N
