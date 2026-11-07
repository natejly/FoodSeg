#!/bin/bash
#SBATCH --job-name=n5kdens
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# Per-ingredient density fit on Nutrition5k (CPU). Volumes are cached in the output dir (resumable).
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
cd $P/pipeline
$P/envs/thesis/bin/python -u -m eval.n5k_density_fit $P/datasets/Nutrition5k --masks $P/results/n5k/masks_sam3 \
    --out $P/results/n5k/density_fit --workers 8
