#!/bin/bash
#SBATCH -J oa_fetch
#SBATCH -p day
#SBATCH -c 2
#SBATCH --mem=8G
#SBATCH -t 04:00:00
#SBATCH --nice=300
#SBATCH -o /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/openassets/logs/fetch_%j.log
# Anonymous download of Poly Haven / GSO / ambientCG (see pipeline/eval/openassets_fetch.py). CPU only.
# CODE_DIR = deployed copy of the worktree's pipeline/ (default: $S/openassets/code)
set -u
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE_DIR:-$S/openassets/code}
cd "$CODE/pipeline"
$P/envs/synth/bin/python -m eval.openassets_fetch --out "$S/openassets/raw" "$@"
echo "- $(date -Is) fetch job $SLURM_JOB_ID finished rc=$?" >> $S/openassets/STATUS.md
