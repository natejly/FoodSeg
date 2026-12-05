#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --job-name=mf3_e2diag
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:40:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/mf3d/logs/%x-%j.out
# MF3D EASY-single stage 2a: the E2_near_plane diagnosis (pipeline/tools/mf3_e2diag.py scan).  CPU only, minutes; reads the kept scans / specs of every attempt (accepted: $ROOT/{gen,T2,T6}, rejected:
# $ROOT/rejected/<sid>.a<k>/...), renders nothing, runs no pipeline stage, reads no volume estimate.  Writes only under $OUT (default $ROOT/redraw/diag).
#   env: CODE (deployed code dir), ROOT (default $S/mf3d), OUT, DIAG (path of mf3_e2diag.py; default $CODE/pipeline/tools/mf3_e2diag.py), SIDS (optional, space separated)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ROOT=${ROOT:-$S/mf3d}; OUT=${OUT:-$ROOT/redraw/diag}; DIAG=${DIAG:-$CODE/pipeline/tools/mf3_e2diag.py}
case "$ROOT" in $S/mf3d|$S/mf3d/*) ;; *) echo "REFUSED: ROOT must be under $S/mf3d"; exit 2;; esac
case "$OUT" in $S/mf3d/*) ;; *) echo "REFUSED: OUT must be under $S/mf3d"; exit 2;; esac
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline || exit 2
mkdir -p "$OUT"
echo "mf3_e2diag: code $(cut -c1-8 $CODE/COMMIT 2>/dev/null) root $ROOT out $OUT script $DIAG $(date -Is)"
python "$DIAG" scan --root "$ROOT" --out "$OUT" ${SIDS:+--sids "$SIDS"} > "$OUT/scan.log" 2>&1; RC=$?
tail -n 5 "$OUT/scan.log"
echo "rc=$RC $(date -Is)"
if [ "$RC" -eq 0 ]; then echo "OK $(date -Is)" > "$OUT/DONE"; else echo "FAILED rc=$RC $(date -Is)" > "$OUT/FAILED"; fi
exit $RC
