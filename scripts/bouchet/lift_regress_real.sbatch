#!/bin/bash
#SBATCH --job-name=lift_real
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A.out
# Regression: both real demo scans, current pipeline_lift code, the SAM 3 masks of integrated_v1/real (no GPU), volume auto + plane.
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$PROJ/pipeline_lift/pipeline
SCR=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/real_alt
REF=$PROJ/results/metafood3d/e2e/runs/integrated_v1/real; OUT=$PROJ/results/metafood3d/e2e/runs/lift_v1/real; mkdir -p $OUT
module load miniconda; source activate $PROJ/envs/thesis; cd $CODE; export OMP_NUM_THREADS=2 PYTHONPATH=$CODE
for s in 20261017_213105_scan 20261017_212836_scan; do
  V=$SCR/views_lift/$s; mkdir -p $V; for n in rgb depth conf frames.jsonl meta.json; do ln -sfn "$(readlink -f $SCR/scans/$s/$n)" $V/$n; done
  rm -rf $V/masks $V/lift.npz; cp -r $REF/$s/masks $V/masks
  NM=$(python -c "import json,sys;print(','.join(json.load(open(sys.argv[1]))['names']))" $REF/$s/names.json)
  mkdir -p $OUT/$s
  for vol in plane auto; do python -u -m foodscan.run_meal $V --no-pose-refine --no-support-local --dish-surface off --names "$NM" --volume $vol --no-nutrition --out $OUT/$s/$vol.json > $OUT/$s/$vol.log 2>&1; done
done
