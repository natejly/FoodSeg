#!/bin/bash
#SBATCH --job-name=mf3d_labR
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu,gpu_h100,gpu_h200,gpu_b200
#SBATCH --constraint=gpu:l40s|gpu:a40|gpu:h100|gpu:h200
#SBATCH --gpus=1
#SBATCH --cpus-per-task=6
#SBATCH --mem=48G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# Real multi-item regression for the labelling fix: the two demo scans (kiwi + sweet potato) through SAM 3 + the new run_meal, on
# symlink views (own masks/) of $SCR/scans, names as the demo ($NAMES). Output $OUT/<scan>/result.json (+ masks/instances.json).
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=${CODE:-$PROJ/pipeline_mf3d_labels}   # CODE=.../pipeline_mf3d_robust for the pre-fix baseline
SCR=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/real_alt; NAMES=${NAMES:-"kiwi,sweet potato"}
OUT=${OUT:-$PROJ/results/metafood3d/e2e/runs/labels_v1/real}; mkdir -p "$OUT"
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
module load miniconda CUDA/12.8.0; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$CODE
for s in "${@:-20261017_213105_scan 20261017_212836_scan}"; do for s in $s; do
  V=$SCR/views_$(basename $OUT)/$s; mkdir -p $V
  for n in rgb depth conf frames.jsonl meta.json; do ln -sfn "$(readlink -f $SCR/scans/$s/$n)" $V/$n; done
  rm -rf $V/masks
  python -u -m foodscan.run_meal $V --no-pose-refine --no-support-local --dish-surface off --segment --names "$NAMES" --no-nutrition --out $OUT/$s.json > $OUT/$s.log 2>&1
  mkdir -p $OUT/$s; rsync -a --exclude raw $V/masks/ $OUT/$s/masks/
done; done
