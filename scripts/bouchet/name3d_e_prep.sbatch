#!/bin/bash
#SBATCH --job-name=name3d_eprep
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/name3d/logs/%x-%j.out
# name3d arm E: crops from the sibling track's isolated-item splat renders (read-only).  CPU.  env: CODE [COND]
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
: "${CODE:?}"; COND=${COND:-Iitem}
source $P/envs/vlm/bin/activate
export PYTHONPATH=$CODE/pipeline OMP_NUM_THREADS=2
cd $CODE/pipeline
python -u -m eval.name3d_e_prep --views $S/splat/c/views --cond $COND --b0 $S/name3d/b0 --n3d $S/name3d/bundle_dev --out $S/name3d/e_$COND
rc=$?; echo "$(date -Is) name3d_eprep $COND rc=$rc" | tee -a $S/name3d/STATUS.md
