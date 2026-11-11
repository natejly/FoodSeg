#!/bin/bash
#SBATCH --job-name=mf3d_geom
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
#
# Geometry re-run of A (oracle name + GT masks) on the MF3D fake scans with the support-plane fix (fuse._K), twice per shard:
#   geom_fix   = run_meal --volume plane   (plane closing; the fix alone)
#   geom_carve = run_meal --volume carve   (fix + space carving; mass from the carved volume)
#   NSHARDS=20 sbatch --array=0-19 --export=ALL,NSHARDS=20 scripts/bouchet/mf3d_geom_A.sbatch [mf3d_e2e_run args]
# Runs from the SEPARATE code copy $PROJ/geom_repo/pipeline (scp'd files only); never from the shared $PROJ/pipeline.
# Baseline stays in results/metafood3d/e2e/raw/A. env: SCANS, OUTROOT (default results/metafood3d/e2e/runs)
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
module load miniconda
source activate $PROJ/envs/thesis
cd $PROJ/geom_repo/pipeline
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$PROJ/geom_repo/pipeline
SCANS=${SCANS:-$PROJ/data/metafood3d/e2e_scans}; OUTROOT=${OUTROOT:-$PROJ/results/metafood3d/e2e/runs}
for cfg in fix:plane carve:carve; do
  python -u -m eval.mf3d_e2e_run $SCANS $OUTROOT/geom_${cfg%%:*}/raw A --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --volume ${cfg##*:} \
    --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1} "$@"
done
