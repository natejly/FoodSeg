#!/bin/bash
#SBATCH --job-name=fin
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_final/logs/%x-%A_%a.out
# Final default evaluation, MF3D / NV-3D sets.  Own copy $PROJ/resume_final/code (rsynced by the lead; never sync.sh).  Driven by final_submit.sh.
#   SET = mf3d | nvc | nvd | mf3dd | mf3dn5     CFG = F | P | A | L (output out/$SET/$CFG)     FLAGS = the config's mf3d_e2e_run flags (word-split)     KEYS = comma list (empty = all)
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/resume_final; CODE=$ROOT/code/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$ROOT/code:$CODE
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
case ${SET:?} in
  mf3d)   SC=$PROJ/data/metafood3d/e2e_scans;;
  mf3dd)  SC=$PROJ/resume_pose2/data/mf3d_dd;;
  mf3dn5) SC=$PROJ/resume_hull/data/mf3d_n5;;
  nvc)    SC=$PROJ/data/nv3d_e2e/scans;;
  nvd)    SC=$PROJ/data/nv3d_e2e/scans_dd;;
esac
O=$ROOT/out/$SET/${CFG:?}
K=(); [ -n "${KEYS:-}" ] && K=(--keys "$KEYS")
python -u -m eval.mf3d_e2e_run $SC $O A --variants orbit --volume auto ${FLAGS:-} "${K[@]}" --view-root $ROOT/out/$SET/views_$CFG --shard $T --nshards $N
