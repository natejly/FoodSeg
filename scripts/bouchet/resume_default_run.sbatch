#!/bin/bash
#SBATCH --job-name=rdef
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_default/logs/%x-%A_%a.out
# Carve-stack default check, own copy $PROJ/resume_default (never sync.sh).  Mirrors eval/verify_run.sbatch / detfix_run.sbatch.
#   SET = mf3d | nvc     VAR = new (NO carve flags, refine/S pinned off: all views + shell model + hidden frac) | legacy (--carve-legacy: stride 2, 0.7 mm shell, no hidden model)
#   for s in mf3d nvc; do for v in new legacy; do SET=$s VAR=$v NSHARDS=4 sbatch --array=0-3 --export=ALL scripts/bouchet/resume_default_run.sbatch; done; done
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/resume_default; CODE=$ROOT/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$ROOT:$CODE
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
case ${SET:?} in
  mf3d) SC=$PROJ/data/metafood3d/e2e_scans;;
  nvc)  SC=$PROJ/data/nv3d_e2e/scans;;
esac
case ${VAR:?} in
  new)    F="";;
  legacy) F="--carve-legacy";;
esac
O=$ROOT/out/$SET/$VAR
python -u -m eval.mf3d_e2e_run $SC $O A --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --variants orbit --volume auto $F ${EXTRA:-} --view-root $ROOT/out/$SET/views_$VAR --shard $T --nshards $N
