#!/bin/bash
# CONFIRM-2 SEALING, local half (run from the repo root; calls the cluster through the owner's shared socket; the digests run as a Slurm job, python never on the login node).
#   bash scripts/bouchet/frz_c2_seal.sh COMMIT_SHA [PRESET]      submit the sealing job on the deployment of that commit ($S/frozen2/code_<sha8>, scripts/bouchet/frz_c2_deploy.sh first)
#   bash scripts/bouchet/frz_c2_seal.sh --fetch PRESET [DEST]    (DEST is required for the rehearsal) copy the small outputs back (SEAL2.json, META.json, CHECK.json, the flat files, lists/, s9seal/): one tar over one ssh call
# PRESET real (default): the CONFIRM-2 layout of the capture records (scene lists from the committed results/confirm2cap/lists in the deployment), output $S/frozen2/sealed, DEST results/confirm2/sealed
#   env: EXTRA_SEAL (space separated extra files / dirs relative to the code dir that are hashed too: the thin-sheet prior table and answers, the PAR pack and code)  EXTRA_ABS (NAME=PATH of files outside the code dir, hashed as
#   bytes: the mirror manifest sha256_cluster.txt)  MIN_N (default 100)
# PRESET rehearsal: the 95 validation plates (capture 1 valcap/T2, repeats valrep/rep2 and rep3, stock nightgen2), ALLOW_UNDERPOWERED, no s9 root, paths that may not contain seal2 or confirm2; output $S/frozen2/rehearsal/sealed,
#   DEST a local directory outside the repository (given on the command line).
# Cluster rule: socket first (`ls ~/.ssh/cm | wc -l`, 0 = no call at all), the one ssh form, one call per step, no polling loop (the wait is bash scripts/tools/cluster_wait.sh --jobs <id>).  env C2_SSH = test hook.
set -euo pipefail
S=${S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
if [ -n "${C2_SSH:-}" ]; then SSH=$C2_SSH
else
  [ "$(ls ~/.ssh/cm 2>/dev/null | wc -l)" -gt 0 ] || { echo "no ssh socket (ls ~/.ssh/cm | wc -l is 0): no cluster call is made"; exit 3; }
  SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p bouchet"
fi
if [ "${1:-}" = --fetch ]; then
  PRESET=${2:?PRESET}; 
  case $PRESET in real) OUT=$S/frozen2/sealed; DEST=${3:-results/confirm2/sealed};; real2) OUT=$S/frozen2/sealed_2; DEST=${3:-results/confirm2/sealed_2};; rehearsal) OUT=$S/frozen2/rehearsal/sealed; DEST=${3:?DEST (a local directory for the rehearsal seal; outside the repository)};; *) echo "PRESET must be real | rehearsal"; exit 2;; esac
  mkdir -p "$DEST"
  $SSH "cd $OUT && test -f SEAL2.json && tar -c SEAL2.json META.json CHECK.json SEAL2.flat SEAL2.files.sha256 SEAL2.absent SEAL2.json.sha256 lists \$([ -d s9seal ] && echo s9seal) \$([ -f ENV_RECORD.json ] && echo ENV_RECORD.json)" | tar -x -C "$DEST"
  echo "fetched the small outputs of $OUT into $DEST"; exit 0
fi
ARG=${1:?COMMIT_SHA}; PRESET=${2:-real}
case "${NEWSEAL_LOG:-}" in *\'*) echo "REFUSED: NEWSEAL_LOG holds a quote"; exit 2;; esac
[ -z "${NEWSEAL_LOG:-}" ] || [ "$PRESET" = real ] || { echo "REFUSED: NEWSEAL_LOG (a new seal after two cancelled issues) is for the real preset only"; exit 2; }
[[ $ARG =~ ^[0-9a-f]{8,40}$ ]] || { echo "REFUSED: the commit must be a hexadecimal sha of 8 to 40 digits, not '$ARG'"; exit 2; }
FULL=$(git rev-parse --verify "$ARG^{commit}"); C=${FULL:0:8}
CODE=$S/frozen2/code_$C
case $PRESET in
  real)
    B=$S/seal2; L=$CODE/results/confirm2cap/lists; OUT=$S/frozen2/sealed
    if [ -n "${NEWSEAL_LOG:-}" ]; then OUT=$S/frozen2/sealed_2; fi      # a NEW SEAL (version 6): another directory; the sealing job refuses it unless both issues of the launcher were cancelled by the gate (c2_newseal_check)
    ARGS="--ids $L/confirm2_plates_primary.txt --stock-root $B/ng/gen/scans --t2-root $B/T2/scans --rep-root rep2=$B/rep2/scans --rep-root rep3=$B/rep3/scans --rep-ok rep2=$L/confirm2_rep2_ok.txt --rep-ok rep3=$L/confirm2_rep3_ok.txt"
    ARGS+=" --var-root $B/var --qa-dir $B/qa --qa-rep-dir $B/qa_rep --summary $L/confirm2cap_summary.json --sset confirm --min-n ${MIN_N:-100} --sid-range 996000:998000"
    ROOTS=main,rep2,rep3,v3b_nom,v3b_high,s9
    ARGS+=" --require-roots $ROOTS --extra docs/CONFIRM2_PREREG.md --extra results/confirm2cap/lists --extra docs/VAL_REPEAT.md --extra docs/FULL_PLATES_CHAIN.md --extra docs/FULL_PLATES_THIN.md --extra docs/FULL_PLATES_KCAL.md --extra docs/CONFIRM_ANATOMY.md --extra results/frozen2/hold_families.txt --extra docs/CONFIRM_PREREG.md --extra docs/CONFIRM_RESULTS.md --extra results/confirm/sealed/SEAL.json --extra results/confirm/main/summary.json"
    for x in ${EXTRA_SEAL:-}; do ARGS+=" --extra $x"; done
    for x in ${EXTRA_ABS:-}; do ARGS+=" --extra-abs $x"; done;;
  rehearsal)
    L=$CODE/results; OUT=$S/frozen2/rehearsal/sealed
    ARGS="--ids $L/valcap/val_plates_both.txt --stock-root $S/nightgen2/gen/scans --t2-root $S/valcap/T2/scans --rep-root rep2=$S/valrep/rep2/scans --rep-root rep3=$S/valrep/rep3/scans"
    ARGS+=" --rep-ok rep2=$L/valrep/val_plates_rep2_ok.txt --rep-ok rep3=$L/valrep/val_plates_rep3_ok.txt --qa-dir $S/valcap/qa --qa-rep-dir $S/valrep/qa --summary $L/valcap/valcap_summary.json"
    ARGS+=" --sset val --min-n 100 --allow-underpowered --allow-partial-repeats --no-s9 --forbid-paths seal2,confirm2 --require-roots main,rep2,rep3 --extra docs/CONFIRM2_PREREG.md --extra results/valcap/val_plates_both.txt --extra docs/VAL_REPEAT.md --extra docs/FULL_PLATES_CHAIN.md --extra docs/FULL_PLATES_THIN.md --extra docs/FULL_PLATES_KCAL.md --extra docs/CONFIRM_ANATOMY.md --extra results/frozen2/hold_families.txt --extra docs/CONFIRM_PREREG.md --extra docs/CONFIRM_RESULTS.md --extra results/confirm/sealed/SEAL.json --extra results/confirm/main/summary.json"
    ;;
  *) echo "PRESET must be real | rehearsal"; exit 2;;
esac
ARGS+=" --commit $FULL --workers 16"
J=$($SSH "test -f $CODE/COMMIT && mkdir -p $S/frozen2/logs && export CODE=$CODE OUT=$OUT ENV_RECORD=1 SEAL_ARGS='$ARGS' NEWSEAL_LOG='${NEWSEAL_LOG:-}'; sbatch --parsable --export=ALL $CODE/scripts/bouchet/frz_c2_seal.sbatch")
echo "sealing job $J (commit $FULL, preset $PRESET, output $OUT, log $S/frozen2/logs/fz2_seal-$J.out); wait: bash scripts/tools/cluster_wait.sh --jobs $J ; then: bash scripts/bouchet/frz_c2_seal.sh --fetch $PRESET"
