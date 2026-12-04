#!/bin/bash
# THE SEALED-SET COMMAND of family M (docs/FAMILY_M.md section 7; docs/CONFIRM_PREREG.md B15).  Run it ONLY after the primary sealed run is over and its tables are published (the marker
# $S/frozen/confirm/RUN_DONE exists).  CPU only, no SAM 3, no namer: it reads the masks, dumps, names, A1 cache and kcal cache that the primary run SAVED under $S/frozen/confirm/main and writes to a NEW
# root $S/famm/sealed/main; it changes no sealed file (the primary root and the seal directory are only read; the family-M root is refused when it lies inside a sealed tree).
#   bash <CODE>/scripts/bouchet/fm_sealed.sh <CODE>          (login node, bash only; CODE = `bash scripts/bouchet/fm_deploy.sh <commit>` output, deployed OUTSIDE $S/frozen)
# Submits the chain fm_prep -> fm_m (array of NSH) -> fm_mprice -> fm_scoreM and prints the id of the last job (also in $OUT/LAST_JOB); then, when it has ended, the tables:
#   python -m eval.famm_table dev --auto $S/frozen/confirm/main/score --m $OUT/score_rows --out <dir>        (CPU, any machine with the repo and both row directories)
set -euo pipefail
CODE=${1:?CODE (the fm_deploy.sh output)}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CONFIRM=${FM_CONFIRM_ROOT:-$S/frozen/confirm}      # FM_CONFIRM_ROOT exists for the REHEARSAL on a copy of the DEV layout (docs/FAMILY_M.md section 7); the real command leaves it unset
SRC=$CONFIRM/main; SEALDIR=$CONFIRM/sealed; OUT=${OUT:-$S/famm/sealed/main}
test -e $CONFIRM/RUN_DONE || { echo "FATAL: the primary sealed run is not over (no $CONFIRM/RUN_DONE): family M runs AFTER it"; exit 1; }
test -f $SRC/score/rows_items.csv -a -f $SRC/score/rows_scenes.csv || { echo "FATAL: the primary root has no scored rows ($SRC/score)"; exit 1; }
test -f $SEALDIR/META.json || { echo "FATAL: no $SEALDIR/META.json"; exit 1; }
N=$(ls -d $SRC/runs/BASE/*/*.masks 2>/dev/null | wc -l)
[ "$N" -ge 1 ] || { echo "FATAL: the primary run saved no masks (runs/BASE/*/*.masks): family M cannot be computed from it"; exit 1; }
case "$OUT" in *frozen/confirm*|*confirmcap*|*nightgen2*) echo "FATAL: OUT is inside a sealed tree"; exit 1;; esac
echo "primary root $SRC: $N BASE cells with saved masks; family-M root $OUT"
ARMS=BASE,CAP,SEG,FROZEN1 CAPS=T0,T2 CAPARG="" NSH=${NSH:-56} AUTO_RUN=0 SCORE=1 SCORE_AUTO=0 META=$SEALDIR/META.json TIME=12:00:00 JOBPFX=fm \
  bash $CODE/scripts/bouchet/fm_family.sh $CODE $SRC $OUT
