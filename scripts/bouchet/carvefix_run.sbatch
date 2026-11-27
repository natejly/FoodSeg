#!/bin/bash
#SBATCH --job-name=cvfix
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_carve/logs/%x-%A_%a.out
# Carve fixes A/B/C on MF3D / NV-3D, own copy resume_carve (never sync.sh).  SET = mf3d | nvc | nvd ; VAR = default|A|B|C|AC|ABC
#   for v in default A B C AC ABC; do sbatch --array=0-3 --export=ALL,SET=mf3d,VAR=$v,NSHARDS=4 scripts/bouchet/carvefix_run.sbatch; done
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/resume_carve; CODE=$ROOT/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$ROOT:$CODE
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
case ${SET:?} in
  mf3d) SC=$PROJ/data/metafood3d/e2e_scans;;
  nvc)  SC=$PROJ/data/nv3d_e2e/scans;;
  nvd)  SC=$PROJ/data/nv3d_e2e/scans_dd;;
esac
case ${VAR:?} in
  default) F="";;
  A) F="--carve-all-views";;
  B) F="--carve-gate-centre food";;
  C) F="--carve-shell-model";;
  AC) F="--carve-all-views --carve-shell-model";;
  ABC) F="--carve-all-views --carve-gate-centre food --carve-shell-model";;
esac
F="--carve-legacy $F"   # pinned: VAR names are relative to the pre-2026-11 default
O=$ROOT/out/$SET/$VAR
python -u -m eval.mf3d_e2e_run $SC $O A --variants orbit --volume auto $F --view-root $ROOT/out/$SET/views_$VAR --shard $T --nshards $N
