#!/bin/bash
#SBATCH --job-name=prf_mf3d
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# MF3D A orbit (125 watertight non-bowl keys; held-out categories = odd categories), shipped pipeline +- --pose-refine, own copy resume_pose.
#   CFG=<name> EXTRA='--pose-refine [--pose-refine-kw={...}]' NSHARDS=n sbatch --array=0-(n-1) ...   -> $ROOT/out/mf3d/$CFG/A/orbit/<key>.json
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/resume_pose; O=$ROOT/out/mf3d
module load miniconda; source activate $PROJ/envs/thesis
cd $ROOT/pipeline; export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$ROOT:$ROOT/pipeline
SCANS=$PROJ/data/metafood3d/e2e_scans; KEYS=$PROJ/pipeline_posecorr/out/keys.txt
python -u -m eval.mf3d_e2e_run $SCANS $O/${CFG:?} A --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --variants orbit --volume auto --keys "$(cat $KEYS)" --view-root $O/views_$CFG \
  --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} ${EXTRA:-}
