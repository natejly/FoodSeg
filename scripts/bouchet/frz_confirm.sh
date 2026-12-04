#!/bin/bash
# THE ONE COMMAND of the sealed CONFIRM scoring (docs/CONFIRM_PREREG.md 8.2 step 2, docs/FROZEN_CONFIG.md section 6).  RUN ON THE CLUSTER (login node; it only submits Slurm jobs):
#   ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet 'bash <CODE>/scripts/bouchet/frz_confirm.sh <CODE> <SEALDIR>'
#     CODE     the deployed code dir of the SEALED commit ($S/frozen/code_<sha8>)
#     SEALDIR  directory written by scripts/bouchet/frz_seal.sh: SEAL.json, META.json, lists/{main,v3b_nom,v3b_high}/{T0,T2}.txt
# One dependency chain per sensor root, run one after the other (the next chain waits for the scorer of the previous one, afterany), each = scripts/bouchet/frz_all.sh with the seal:
#   main      iphone_v2, all arms (BASE CAP SEG FROZEN1 NAM8 + diagnostics GTM_* ORN_*)                       -> $OUTBASE/main
#   v3b_nom   S1: BASE (stock scan) and FROZEN1 (T2 scan) on the nominal lidar_v3b variants                   -> $OUTBASE/v3b_nom
#   v3b_high  S2: the same on the high-bias variants                                                         -> $OUTBASE/v3b_high
#   e2only    only if the kit wrote lists/e2only: S10, the scenes failing ONLY the near-plane gate, all arms, T2 without the offending low frames -> $OUTBASE/e2only
#   s9        only if the kit wrote lists/s9 (> 5 % of the accepted scenes absent for a T2 failure): BASE alone on those scenes' stock scans -> $OUTBASE/s9
# Every chain refuses to start when its output root holds a RUN_MARKER (one run per root) and when `frozen_seal verify` fails.  Output base: $OUTBASE (default $S/frozen/confirm).
# CONFIRM_SEQ (how the roots follow each other): gpu (default) = the next chain starts after the LAST GPU JOB of the previous one (one GPU job at a time overall; the previous scorer may still run on the CPU),
#   full = after the previous scorer, none = the chains are independent (up to three GPU jobs at once; use when the GPUs are free).
set -euo pipefail
CODE=${1:?CODE}; SEALDIR=${2:?SEALDIR}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
OUTBASE=${OUTBASE:-$S/frozen/confirm}
SEAL=$SEALDIR/SEAL.json
test -f "$SEAL" || { echo "FATAL: $SEAL missing"; exit 1; }
SEQ=${CONFIRM_SEQ:-gpu}
prev=""; last=""; main_last=""
for R in main v3b_nom v3b_high; do
  L=$SEALDIR/lists/$R
  if [ ! -s "$L/T0.txt" ]; then echo "skip root $R: no scenes in $L"; continue; fi
  if [ "$R" = main ]; then AS=all; VAR=iphone_v2; else AS=variant; VAR=$R; fi
  AFTER=$prev ARMSET=$AS VARIANT=$VAR bash "$CODE/scripts/bouchet/frz_all.sh" "$CODE" "$OUTBASE/$R" "$L" "$SEAL"
  last=$(cat "$OUTBASE/$R/LAST_JOB"); [ "$R" = main ] && main_last=$last
  case $SEQ in gpu) prev=$(cat "$OUTBASE/$R/LAST_GPU_JOB");; full) prev=$last;; none) prev="";; *) echo "FATAL: CONFIRM_SEQ must be gpu | full | none"; exit 1;; esac
done
if [ -s "$SEALDIR/lists/e2only/T0.txt" ]; then   # S10 (docs/CONFIRM_PREREG.md appendix B): the scenes that fail ONLY the near-plane gate, T2 = the sealed capture without the offending low frames; all arms; after the primary scoring
  AFTER=${main_last:-$prev} ARMSET=all VARIANT=iphone_v2 ROOTNAME=e2only bash "$CODE/scripts/bouchet/frz_all.sh" "$CODE" "$OUTBASE/e2only" "$SEALDIR/lists/e2only" "$SEAL"
  last=$(cat "$OUTBASE/e2only/LAST_JOB")
fi
if [ -s "$SEALDIR/lists/s9/T0.txt" ]; then      # S9 (docs/CONFIRM_PREREG.md section 5): written by the kit only when > 5 % of the accepted scenes are absent for a T2 failure; BASE alone, stock scans, after the primary scoring
  AFTER=${main_last:-$prev} ARMSET=base CAPS=T0 VARIANT=iphone_v2 bash "$CODE/scripts/bouchet/frz_all.sh" "$CODE" "$OUTBASE/s9" "$SEALDIR/lists/s9"
  last=$(cat "$OUTBASE/s9/LAST_JOB")
fi
echo "confirm chains submitted under $OUTBASE; scorer job ids: see $OUTBASE/*/LAST_JOB; the last submitted scorer = $last (with CONFIRM_SEQ=none wait for ALL of them)"
ls $OUTBASE/*/LAST_JOB | xargs cat | tr '\n' ' ' > "$OUTBASE/LAST_JOBS"
