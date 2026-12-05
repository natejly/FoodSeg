#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --job-name=mf3_final
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/mf3d/logs/%x-%j.out
# MF3D EASY-single, last job (submitted --dependency=afterany:<array> by mf3_submit.sh): `mf3cap lists` (paired lists lists/<all|dev|test>/<capture>.txt, lists/summary.json, lists/FINAL_OK when every scene
# has a done or dead marker), then the completion marker $ROOT/ctl/DONE whose FIRST WORD is COMPLETE when every scene (of this submission: env SIDS for a canary) has a done or dead marker, else the reason
# (INCOMPLETE ...: resubmit the array, it only redoes open scenes).  When `lists` failed (a done scene that does not re-check, ids that differ from the plan) $ROOT/FAILED is written as well and DONE starts with LISTS_FAILED.
#   env: CODE (deployed code dir), MF3_ROOT (default $S/mf3d), SIDS (canary), MF3_LOCAL=1 + MF3_PYTHON (local tests)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=${MF3_S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
CODE=${CODE:?}; ROOT=${MF3_ROOT:-$S/mf3d}; PY=${MF3_PYTHON:-python}
case "$ROOT" in $S/mf3d*) ;; *) echo "REFUSED: ROOT must be under $S/mf3d (got $ROOT)"; exit 2;; esac
if [ "${MF3_LOCAL:-0}" != 1 ]; then module load miniconda; source activate $P/envs/thesis; fi
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline || exit 2
mkdir -p "$ROOT/ctl" "$ROOT/logs"
echo "mf3_final: code $(cut -c1-8 $CODE/COMMIT 2>/dev/null) root $ROOT $(date -Is)"
$PY -m eval.mf3cap lists --out "$ROOT" --plan "$ROOT/plan/plan.json" > "$ROOT/logs/final_lists.log" 2>&1; LRC=$?
tail -n 6 "$ROOT/logs/final_lists.log"
SARGS=(); [ -n "${SIDS:-}" ] && SARGS=(--sids "$SIDS")
STAT=$($PY -m eval.mf3cap status --out "$ROOT" --plan "$ROOT/plan/plan.json" ${SARGS[@]+"${SARGS[@]}"} --check 2>&1); SRC=$?
COUNTS=$(echo "$STAT" | head -n 1); WHY=$(echo "$STAT" | tail -n 1)
if [ "$LRC" -ne 0 ]; then
  echo "lists failed (rc=$LRC): $(tail -n 3 "$ROOT/logs/final_lists.log" | tr '\n' ' ')" > "$ROOT/FAILED"
  echo "LISTS_FAILED rc=$LRC $COUNTS (see $ROOT/logs/final_lists.log) $(date -Is)" > "$ROOT/ctl/DONE"
elif [ "$SRC" -eq 0 ]; then
  echo "COMPLETE $COUNTS${SIDS:+ canary} $(date -Is)" > "$ROOT/ctl/DONE"
else
  echo "INCOMPLETE: $WHY ($COUNTS); resubmit the array (open scenes resume) $(date -Is)" > "$ROOT/ctl/DONE"
fi
echo "ctl/DONE: $(cat "$ROOT/ctl/DONE")"
exit 0
