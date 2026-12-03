#!/bin/bash
#SBATCH --job-name=poolwide_closure
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/logs/%x-%j.out
# poolwide truth audit: underside volume contribution of every closed mesh. env CODE
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
module load miniconda; source activate $P/envs/sam3d
export PYTHONPATH=$S/poolwide/pylib:${CODE:?}/pipeline
export OMP_NUM_THREADS=1
cd $CODE/pipeline
python -m eval.poolwide_audit closure --work $S/poolwide/repair/work --census $S/poolwide/repair/census.jsonl --out $S/poolwide/repair/closure.jsonl --workers 8
