#!/bin/bash
#SBATCH --job-name=verif
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/verify/logs/%x-%A_%a.out
# Verification re-runs of the hull-excess claims, commit 88aab05a, own dir $PROJ/verify (copy of the worktree).
# Same SET/VAR case table as scripts/bouchet/hull_run.sbatch.  EXTRA = extra run_meal args; TAG = output-dir prefix.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/verify; CODE=$ROOT/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$ROOT:$CODE
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
case ${SET:?} in
  mf3d)   SC=$PROJ/data/metafood3d/e2e_scans;;
  mf3dd)  SC=$PROJ/resume_pose2/data/mf3d_dd;;
  nvc)    SC=$PROJ/data/nv3d_e2e/scans;;
  nvd)    SC=$PROJ/data/nv3d_e2e/scans_dd;;
esac
case ${VAR:?} in
  default) F="";;
  fAC) F="--carve-all-views --carve-shell-model --carve-hidden-model frac";;
esac
F="--carve-legacy $F"   # pinned: VAR names are relative to the pre-2026-11 default
O=$ROOT/out/$SET/${TAG:-}$VAR
python -u -m eval.mf3d_e2e_run $SC $O A --variants orbit --volume auto $F ${EXTRA:-} --view-root $ROOT/out/$SET/views_${TAG:-}$VAR --shard $T --nshards $N
