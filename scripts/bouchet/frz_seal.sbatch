#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --job-name=frz_seal
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/frozen/logs/%x-%j.out
# Sealing kit, cluster half (python on a compute node): eval.frozen_seal seal.  Reads file names, sizes, bytes (hashes) and QA JSONs; opens no image, runs no method.
#   env: CODE (deployed code dir of the commit to seal)  OUT (seal dir)  SEAL_ARGS (the arguments of `frozen_seal seal` after --code / --out)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; OUT=${OUT:?}; SEAL_ARGS=${SEAL_ARGS:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
python -u -m eval.frozen_seal seal --code $CODE --out $OUT $SEAL_ARGS
rc=$?
echo "$(date -Is) frz_seal rc=$rc out $OUT" >> /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/frozen/STATUS.md
exit $rc
