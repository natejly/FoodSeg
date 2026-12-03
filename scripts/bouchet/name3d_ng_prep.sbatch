#!/bin/bash
#SBATCH --job-name=name3d_ngprep
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=06:00:00
#SBATCH --array=0-7
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/name3d/logs/%x-%A_%a.out
# name3d: bundles of the nightgen val scenes (GT instances) for the larger DEV-like check.  CPU array, read-only on the scans.  env: CODE
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
: "${CODE:?}"
source $P/envs/vlm/bin/activate
export PYTHONPATH=$CODE/pipeline OMP_NUM_THREADS=2
cd $CODE/pipeline
python -u -m eval.name3d_ng_prep --scans $S/nightgen/gen/scans --manifest $P/nightgen/manifest.jsonl --split val --out $S/name3d/ng --worker $SLURM_ARRAY_TASK_ID --nworkers 8
rc=$?; echo "$(date -Is) name3d_ngprep task $SLURM_ARRAY_TASK_ID rc=$rc" | tee -a $S/name3d/STATUS.md
