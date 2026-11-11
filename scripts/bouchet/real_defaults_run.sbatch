#!/bin/bash
#SBATCH --job-name=rdef2
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_default2/logs/%x-%A_%a.out
# Mask-evidence default check (opt-in flags vs new default), own copy $PROJ/resume_default2 (never sync.sh).  Driven by real_defaults_submit.sh.
#   SET = mf3d | nvc | nvd | mf3dd | mf3dn5     CFG = output name (out/$SET/$CFG)     F = extra mf3d_e2e_run flags (word-split)
#   RKW = pose-refine kwargs JSON (empty = refine off)    KEYS = comma list (empty = all)    NSHARDS = array size
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/resume_default2; CODE=$ROOT/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$ROOT:$CODE
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
case ${SET:?} in
  mf3d)   SC=$PROJ/data/metafood3d/e2e_scans;;
  mf3dd)  SC=$PROJ/resume_pose2/data/mf3d_dd;;
  mf3dn5) SC=$PROJ/resume_hull/data/mf3d_n5;;
  nvc)    SC=$PROJ/data/nv3d_e2e/scans;;
  nvd)    SC=$PROJ/data/nv3d_e2e/scans_dd;;
esac
O=$ROOT/out/$SET/${CFG:?}
R=(); [ -n "${RKW:-}" ] && R=(--pose-refine --pose-refine-kw "$RKW")
K=(); [ -n "${KEYS:-}" ] && K=(--keys "$KEYS")
python -u -m eval.mf3d_e2e_run $SC $O A --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --variants orbit --volume auto ${F:-} "${R[@]}" "${K[@]}" --view-root $ROOT/out/$SET/views_$CFG --shard $T --nshards $N
