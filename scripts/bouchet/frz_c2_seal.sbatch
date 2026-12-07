#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=16
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --job-name=fz2_seal
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/frozen2/logs/%x-%j.out
# CONFIRM-2 sealing kit, cluster half (python on a compute node): eval.c2_seal seal.  Reads file names, sizes, bytes (hashes) and QA JSONs; opens no image, runs no method.
#   env: CODE (deployed code dir of the commit to seal)  OUT (seal dir)  SEAL_ARGS (the arguments of `c2_seal seal` after --code / --out)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; OUT=${OUT:?}; SEAL_ARGS=${SEAL_ARGS:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
python -u -m eval.c2_seal seal --code $CODE --out $OUT $SEAL_ARGS
rc=$?
echo "$(date -Is) frz_c2_seal rc=$rc out $OUT" >> $S/frozen2/STATUS.md
exit $rc
