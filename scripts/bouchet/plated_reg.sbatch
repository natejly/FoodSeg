#!/bin/bash
#SBATCH --job-name=plreg
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_plated/logs/%x-%A_%a.out
# Regression guard for the plated-scene work: the final no-flag run_meal on the single-item sets (as final_run.sbatch, own code copy $ROOT/$CODE).
#   CODE = code_final | code_base     SET = mf3d | nvc | nvd | mf3dd | mf3dn5     CFG label (output out/reg_$CODE/$SET/$CFG, default F = no flags)     KEYS = comma list (mf3dd held-out)
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/resume_plated; CODEDIR=$ROOT/${CODE:?}/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODEDIR; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$ROOT/$CODE:$CODEDIR
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
case ${SET:?} in
  mf3d)   SC=$PROJ/data/metafood3d/e2e_scans;;
  mf3dd)  SC=$PROJ/resume_pose2/data/mf3d_dd;;
  mf3dn5) SC=$PROJ/resume_hull/data/mf3d_n5;;
  nvc)    SC=$PROJ/data/nv3d_e2e/scans;;
  nvd)    SC=$PROJ/data/nv3d_e2e/scans_dd;;
esac
O=$ROOT/out/reg_$CODE/$SET/${CFG:-F}
K=(); [ -n "${KEYS:-}" ] && K=(--keys "$KEYS")
python -u -m eval.mf3d_e2e_run $SC $O A --variants orbit --volume auto ${FLAGS:-} "${K[@]}" --view-root $ROOT/out/reg_$CODE/$SET/views_${CFG:-F} --shard $T --nshards $N
