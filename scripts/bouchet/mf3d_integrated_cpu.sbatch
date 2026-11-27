#!/bin/bash
#SBATCH --job-name=mf3d_intC
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Integrated benchmark CPU runs on pipeline_integrated. CFG = Aplane | Aauto | Bauto.
#   A* = oracle names + GT masks (TSDF fuse is CPU); Bauto reuses the masks + VLM names of the plane B run (mf3d_integrated_B.sbatch).
#   NSHARDS=20 sbatch --array=0-19 --export=ALL,NSHARDS=20,CFG=Aplane scripts/bouchet/mf3d_integrated_cpu.sbatch
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$PROJ/pipeline_integrated/pipeline
SCANS=$PROJ/data/metafood3d/e2e_scans; VIEWS=$PROJ/data/metafood3d/e2e_scans_integrated; R=$PROJ/results/metafood3d/e2e/runs/integrated_v1
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE
S="--shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}"
case ${CFG:?} in
  Aplane) python -u -m eval.mf3d_e2e_run $SCANS $R/plane/raw A --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --volume plane --view-root $VIEWS/Aplane $S "$@";;
  Aauto)  python -u -m eval.mf3d_e2e_run $SCANS $R/auto/raw A --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --volume auto --view-root $VIEWS/Aauto $S "$@";;
  Bauto)  python -u -m eval.mf3d_e2e_run $SCANS $R/auto/raw B --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --volume auto --view-root $VIEWS/Bauto --reuse-masks $VIEWS/Bplane --names-from $R/plane/raw $S "$@";;
esac
