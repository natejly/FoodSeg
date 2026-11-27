#!/bin/bash
#SBATCH --job-name=driftc_mf
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=4:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# MF3D orbit (oracle names + GT masks, --volume auto) and the 2 real scans, baseline vs plane-corrected poses. Own code copy $P/pc/mf3d_repo (= pipeline_integrated).
#   sbatch drift_correct_mf3d.sbatch base|corr     outputs under $P/pc/mf3d_out/<cond>; source scans and integrated_v1 results are only read.
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; CODE=$P/pc/mf3d_repo/pipeline; C=$1; O=$P/pc/mf3d_out/$C
SC=$P/data/metafood3d/e2e_scans; REAL=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/real_alt/scans; IV=$P/results/metafood3d/e2e/runs/integrated_v1/real
module load miniconda; source activate $P/envs/thesis
cd $CODE; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$CODE
ID=""; [ $C = base ] && ID="--identity"
python -u -m eval.drift_plane_correct views $SC $O/views --variants orbit $ID > $O.views.log 2>&1 || true
python -u -m eval.mf3d_e2e_run $SC $O/raw A --no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2 --volume auto --view-root $O/views --variants orbit
for s in 20261017_213105_scan 20261017_212836_scan; do
  V=$O/real/$s; mkdir -p $V.tmp
  python -u -m eval.drift_plane_correct scan $REAL/$s $V $ID > $V.corr.log 2>&1
  rm -rf $V/masks $V/lift.npz; cp -r $IV/$s/masks $V/masks; rm -rf $V/masks/raw
  NM=$(python -c "import json,sys;print(','.join(json.load(open(sys.argv[1]))['names']))" $IV/$s/names.json)
  python -u -m foodscan.run_meal $V --no-pose-refine --no-support-local --dish-surface off --names "$NM" --volume auto --no-nutrition --out $O/real/$s.auto.json > $O/real/$s.run.log 2>&1
done
