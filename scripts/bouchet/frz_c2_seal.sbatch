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
# A seal directory other than the two standard ones is a NEW SEAL (version 6): allowed only when the launcher was issued twice and the gate cancelled both (c2_newseal_check of frz_c2_once.sh: nothing ever started), with a logged decision.
case "$OUT" in
  "$S/frozen2/sealed"|"$S/frozen2/rehearsal/sealed") [ -z "${NEWSEAL_LOG:-}" ] || { echo "REFUSED: NEWSEAL_LOG is set for the standard seal directory $OUT: a new seal goes to a new directory (sealed_2)" >&2; exit 3; };;
  *) . "$CODE/scripts/bouchet/frz_c2_once.sh" || { echo "REFUSED: cannot source frz_c2_once.sh" >&2; exit 4; }
     [ "$OUT" = "$S/frozen2/sealed_2" ] || c2_refuse "the directory of a new seal is $S/frozen2/sealed_2, not $OUT" 3
     [[ "${NEWSEAL_LOG:-}" =~ ^20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]\  ]] || c2_refuse "a new seal needs NEWSEAL_LOG='<header of the COORDINATION.md entry that logged the decision>' (it begins with the entry's date)" 3
     [ ! -e "$OUT" ] || c2_refuse "the directory of the new seal ($OUT) exists" 3
     c2_newseal_check "$S/frozen2/c2" || c2_refuse "$NEWSEAL_WHY" 3;;
esac
if [ "${ENV_RECORD:-0}" = 1 ]; then     # 8.3: the sha256 of every weight file of the chain's configuration, pip freeze, the Python version (compute node: these are gigabytes)
  mkdir -p "$OUT" && python -u -m eval.c2_seal env-record --code "$CODE" --out "$OUT/ENV_RECORD.json" --workers 8 --env vlm=$P/envs/vlm/bin/python --require-env thesis --require-env vlm
  rc=$?
  if [ $rc -ne 0 ]; then echo "$(date -Is) frz_c2_seal ENV RECORD rc=$rc out $OUT: no seal is made (a weight file differs from the first seal's record, or the record is malformed)" >> $S/frozen2/STATUS.md; exit $rc; fi
  SEAL_ARGS="$SEAL_ARGS --env-record $OUT/ENV_RECORD.json"
fi
python -u -m eval.c2_seal seal --code $CODE --out $OUT $SEAL_ARGS
rc=$?
echo "$(date -Is) frz_c2_seal rc=$rc out $OUT" >> $S/frozen2/STATUS.md
exit $rc
