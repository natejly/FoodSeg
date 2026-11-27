#!/bin/bash
#SBATCH --job-name=mf3d_adtest
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A_%a.out
# Mass/volume end-to-end (oracle name + GT masks) per noise condition and volume config: plane | fixed (carve, 2 mm, legacy votes/nbhd) | auto (adaptive).
#   NSHARDS=20 sbatch --array=0-19 --export=ALL,NSHARDS=20 scripts/bouchet/mf3d_adaptive_e2e.sbatch
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
module load miniconda
source activate $PROJ/envs/thesis
cd $PROJ/geom_repo/pipeline
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$PROJ/geom_repo/pipeline
S=$PROJ/data/metafood3d/adaptive_scans; O=$PROJ/results/metafood3d/e2e/runs/geom_adaptive/e2e
for cond in ${CONDS:-s1 s2 s3 s4 ipad}; do
  for cfg in plane fixed auto; do
    case $cfg in
      plane) a="--volume plane";;
      fixed) a="--volume carve --carve-margin-mm 2 --carve-prevote --carve-legacy";;
      auto)  a="--volume auto";;
    esac
    python -u -m eval.mf3d_e2e_run $S/$cond $O/$cond/$cfg A --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 $a --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}
  done
done
