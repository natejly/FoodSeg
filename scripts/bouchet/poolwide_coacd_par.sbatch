#!/bin/bash
#SBATCH --job-name=poolwide_coacd
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/logs/%x-%j.out
# extra CoACD workers on the same cache as a running poolwide_rep job: assets of $A/assets_add33.jsonl in reverse order, N chunks (existing caches are skipped). env CODE, A, N
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; A=${A:?}; N=${N:-8}
module load miniconda; source activate $P/envs/synth
export PYTHONPATH=$CODE/pipeline
cd $CODE/pipeline
tac $A/assets_add33.jsonl > $A/assets_rev.jsonl
split -n l/$N -d $A/assets_rev.jsonl $A/chunk_
for c in $A/chunk_*; do python -m synth.collision --assets $c --cache $A/collision > $c.log 2>&1 & done
wait
echo DONE
