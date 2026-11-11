#!/bin/bash
#SBATCH --job-name=prf_vol
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Volume runs (oracle names + GT masks, run_meal --volume auto) of the NV-3D scans with/without --pose-refine. Own copy resume_pose2.
#   SC=<scans root with orbit/> CFG=<name> EXTRA='--pose-refine [--carve-shell-mm 0.7 --pose-refine-kw {...}]' NSHARDS=n sbatch --array=0-(n-1) ...
#   -> $ROOT/out/vol/$CFG/A/orbit/<key>.json
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_pose2
module load miniconda; source activate $P/envs/thesis
cd $ROOT/pipeline; export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$ROOT/pipeline
SC=${SC:-$P/data/nv3d_e2e/scans_dd}
python -u -m eval.mf3d_e2e_run $SC $ROOT/out/vol/$CFG A --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --variants orbit --volume auto --view-root $ROOT/out/views/$CFG \
  --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} ${KEYS:+--keys "$KEYS"} $EXTRA
