#!/bin/bash
#SBATCH --job-name=name3d_parity
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --time=00:40:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/name3d/logs/%x-%j.out
# name3d: PointBERT backbone parity, my re-implementation vs the repository's reference code (read first), CPU.  env: CODE
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
: "${CODE:?}"
source $P/envs/vlm/bin/activate
export PYTHONPATH=$CODE/pipeline:$S/name3d/envs/oc_site
cd $CODE/pipeline
python -u -m eval.name3d_pointllm_parity --repo $S/name3d/repos/pointllm_src --model $S/name3d/models/pointllm_7b_v12 --pts $S/name3d/bundle_dev/gt/s901000/pts_1.npz 2>&1 | grep -v "Warning\|warn"
rc=$?; echo "$(date -Is) pointllm parity rc=$rc" | tee -a $S/name3d/STATUS.md
