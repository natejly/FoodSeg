#!/bin/bash
#SBATCH --job-name=name3d_realprep
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/name3d/logs/%x-%j.out
# name3d: 3D evidence bundle (views by 3D visibility, geometry, point clouds, crops) of the 2 real iPad scans (docs/NAME_3D.md; docs/REAL_CHECK.md).  CPU, read-only on the scans and masks.  env: CODE
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
: "${CODE:?}"
source $P/envs/vlm/bin/activate
export PYTHONPATH=$CODE/pipeline OMP_NUM_THREADS=2
cd $CODE/pipeline
python -u -m eval.name3d_prep real --real-scans $P/geom_real/scans/20261017_212836_scan $P/geom_real/scans/20261017_213105_scan --masks-from $P/geom_real/masks --out $S/name3d/bundle_real
rc=$?; echo "$(date -Is) name3d_realprep rc=$rc" | tee -a $S/name3d/STATUS.md
