#!/bin/bash
# THE ONE COMMAND of the sealed CONFIRM scoring (docs/CONFIRM_PREREG.md 8.2 step 2, docs/FROZEN_CONFIG.md section 6).  RUN ON THE CLUSTER (login node; it only submits Slurm jobs):
#   ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet 'bash <CODE>/scripts/bouchet/frz_confirm.sh <CODE> <SEALDIR>'
#     CODE     the deployed code dir of the SEALED commit ($S/frozen/code_<sha8>)
#     SEALDIR  directory written by scripts/bouchet/frz_seal.sh: SEAL.json, META.json, lists/{main,v3b_nom,v3b_high}/{T0,T2}.txt
# One dependency chain per sensor root, run one after the other (the next chain waits for the scorer of the previous one, afterany), each = scripts/bouchet/frz_all.sh with the seal:
#   main      iphone_v2, all arms (BASE CAP SEG FROZEN1 NAM8 + diagnostics GTM_* ORN_*)                       -> $OUTBASE/main
#   v3b_nom   S1: BASE (stock scan) and FROZEN1 (T2 scan) on the nominal lidar_v3b variants                   -> $OUTBASE/v3b_nom
#   v3b_high  S2: the same on the high-bias variants                                                         -> $OUTBASE/v3b_high
# Every chain refuses to start when its output root holds a RUN_MARKER (one run per root) and when `frozen_seal verify` fails.  Output base: $OUTBASE (default $S/frozen/confirm).
set -euo pipefail
CODE=${1:?CODE}; SEALDIR=${2:?SEALDIR}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
OUTBASE=${OUTBASE:-$S/frozen/confirm}
SEAL=$SEALDIR/SEAL.json
test -f "$SEAL" || { echo "FATAL: $SEAL missing"; exit 1; }
prev=""
for R in main v3b_nom v3b_high; do
  L=$SEALDIR/lists/$R
  if [ ! -s "$L/T0.txt" ]; then echo "skip root $R: no scenes in $L"; continue; fi
  if [ "$R" = main ]; then AS=all; VAR=iphone_v2; else AS=variant; VAR=$R; fi
  AFTER=$prev ARMSET=$AS VARIANT=$VAR bash "$CODE/scripts/bouchet/frz_all.sh" "$CODE" "$OUTBASE/$R" "$L" "$SEAL"
  prev=$(cat "$OUTBASE/$R/LAST_JOB")
done
echo "confirm chains submitted under $OUTBASE; last job (the scorer of the last root) = $prev: wait for it, nothing else"
echo "$prev" > "$OUTBASE/LAST_JOB"
