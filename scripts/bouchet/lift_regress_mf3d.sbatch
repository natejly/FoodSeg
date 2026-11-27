#!/bin/bash
#SBATCH --job-name=lift_mf3d
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Single-item MF3D regression on the current pipeline_lift code, --volume auto. CFG = A (oracle name + GT masks) | B (reuses the SAM 3 masks + VLM names of integrated_v1; lift/merge/volume re-run).
#   NSHARDS=20 sbatch --array=0-19 --export=ALL,NSHARDS=20,CFG=A scripts/bouchet/lift_regress_mf3d.sbatch
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$PROJ/pipeline_lift/pipeline
SCANS=$PROJ/data/metafood3d/e2e_scans; VIEWS=$PROJ/data/metafood3d/touch_views/mf3d_regress; I=$PROJ/results/metafood3d/e2e/runs/integrated_v1; R=$PROJ/results/metafood3d/e2e/runs/lift_v1/mf3d
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE
S="--shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}"
case ${CFG:?} in
  A) python -u -m eval.mf3d_e2e_run $SCANS $R/A/raw A --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --volume auto --view-root $VIEWS/A $S;;
  B) python -u -m eval.mf3d_e2e_run $SCANS $R/B/raw B --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --volume auto --view-root $VIEWS/B --reuse-masks $PROJ/data/metafood3d/e2e_scans_integrated/Bplane --names-from $I/plane/raw $S;;
esac
