#!/bin/bash
#SBATCH --job-name=name3d_madprep
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:15:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/name3d/logs/%x-%j.out
# name3d: mirror of the Madima23 real-food bundle (REALVAL track, read-only) into the b0 layout; report-only.  CPU.  env: CODE
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
: "${CODE:?}"
source $P/envs/vlm/bin/activate
export PYTHONPATH=$CODE/pipeline
cd $CODE/pipeline
python -u -m eval.name3d_madima_prep --bundle $S/realval/madima23_derived/bundle --vocab $S/name3d/b0/vocab.json --out $S/name3d/madima
rc=$?; echo "$(date -Is) name3d_madprep rc=$rc" | tee -a $S/name3d/STATUS.md
