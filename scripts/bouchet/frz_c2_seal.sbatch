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
if [ "${ENV_RECORD:-0}" = 1 ]; then     # 8.3: the sha256 of every weight file of the chain's configuration, pip freeze, the Python version (compute node: these are gigabytes)
  mkdir -p "$OUT" && python -u -m eval.c2_seal env-record --code "$CODE" --out "$OUT/ENV_RECORD.json" --workers 8
  rc=$?
  if [ $rc -ne 0 ]; then echo "$(date -Is) frz_c2_seal ENV RECORD rc=$rc out $OUT: no seal is made (a weight file differs from the first seal's record, or the record is malformed)" >> $S/frozen2/STATUS.md; exit $rc; fi
  SEAL_ARGS="$SEAL_ARGS --env-record $OUT/ENV_RECORD.json"
fi
python -u -m eval.c2_seal seal --code $CODE --out $OUT $SEAL_ARGS
rc=$?
echo "$(date -Is) frz_c2_seal rc=$rc out $OUT" >> $S/frozen2/STATUS.md
exit $rc
