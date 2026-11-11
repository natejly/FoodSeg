#!/bin/bash
#SBATCH --job-name=mf3d_A
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
#
# Run A (oracle name + GT masks: geometry + density only) on the MF3D fake scans. TSDF fuse is CPU, so no GPU needed.
#   NSHARDS=10 sbatch --array=0-9 --export=ALL,NSHARDS=10 scripts/bouchet/mf3d_e2e_A.sbatch [mf3d_e2e_run args]
# env: SCANS (default data/metafood3d/e2e_scans), RES (default results/metafood3d/e2e/raw)
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
module load miniconda
source activate $PROJ/envs/thesis
cd $PROJ/pipeline
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$PROJ/pipeline
SCANS=${SCANS:-$PROJ/data/metafood3d/e2e_scans}; RES=${RES:-$PROJ/results/metafood3d/e2e/raw}
python -u -m eval.mf3d_e2e_run $SCANS $RES A --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} "$@"
