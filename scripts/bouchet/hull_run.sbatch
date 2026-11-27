#!/bin/bash
#SBATCH --job-name=hullx
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_hull/logs/%x-%A_%a.out
# Hull-excess runs on MF3D / NV-3D (own copy resume_hull, never sync.sh).  SET = mf3d | nvc | nvd | mf3dn5 (sigma 5 mm correlated re-render)
# VAR = default | AC | C (carve-shell-model only, stride 2) | dAC / dC (dump features) | gAC/gC, fAC/fC, rAC/rC (geom/frac/reg estimator)
# EXTRA = extra run args (e.g. --pose-refine).  NSHARDS = array size.
#   for v in dAC dC; do sbatch --array=0-3 --export=ALL,SET=mf3d,VAR=$v,NSHARDS=4 scripts/bouchet/hull_run.sbatch; done
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/resume_hull; CODE=$ROOT/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$ROOT:$CODE
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
case ${SET:?} in
  mf3d)   SC=$PROJ/data/metafood3d/e2e_scans;;
  mf3dn5) SC=$ROOT/data/mf3d_n5;;
  mf3dd)  SC=$PROJ/resume_pose2/data/mf3d_dd;;
  nvc)    SC=$PROJ/data/nv3d_e2e/scans;;
  nvd)    SC=$PROJ/data/nv3d_e2e/scans_dd;;
esac
case ${VAR:?} in
  default) F="";;
  AC) F="--carve-all-views --carve-shell-model";;
  C)  F="--carve-shell-model";;
  dAC) F="--carve-all-views --carve-shell-model --carve-hidden-model dump";;
  dC)  F="--carve-shell-model --carve-hidden-model dump";;
  gAC) F="--carve-all-views --carve-shell-model --carve-hidden-model geom";;
  gC)  F="--carve-shell-model --carve-hidden-model geom";;
  fAC) F="--carve-all-views --carve-shell-model --carve-hidden-model frac";;
  fC)  F="--carve-shell-model --carve-hidden-model frac";;
  rAC) F="--carve-all-views --carve-shell-model --carve-hidden-model reg";;
  rC)  F="--carve-shell-model --carve-hidden-model reg";;
esac
F="--carve-legacy $F"   # pinned: VAR names are relative to the pre-2026-11 default (stride 2, 0.7 mm shell, no hidden model)
O=$ROOT/out/$SET/${TAG:-}$VAR
python -u -m eval.mf3d_e2e_run $SC $O A --variants orbit --volume auto $F ${EXTRA:-} --view-root $ROOT/out/$SET/views_${TAG:-}$VAR --shard $T --nshards $N
