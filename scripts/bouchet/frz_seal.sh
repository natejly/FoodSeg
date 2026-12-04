#!/bin/bash
# SEALING KIT (docs/CONFIRM_PREREG.md 8.2 step 1, docs/FROZEN_AUDIT.md section 7).  NOT run by the audit track on CONFIRM; a later agent runs it when the final scene list exists.  Run from the repo root of the worktree.
#   bash scripts/bouchet/frz_seal.sh COMMIT IDS_FILE SUMMARY_JSON [NAME]
#     COMMIT        the committed state to seal (HEAD of the branch after docs/CONFIRM_PREREG.md has its final text; the deployment is `git archive` of this commit, so uncommitted edits cannot leak in)
#     IDS_FILE      results/confirmcap/confirm_plates_both.txt (scene ids, one per line)
#     SUMMARY_JSON  results/confirmcap/confirmcap_summary.json (metadata of the accepted scenes, QA failures, pending, inputs digest)
#     NAME          seal name (default sealed): everything is written to $S/frozen/confirm/<NAME>/ and copied to results/confirm/<NAME>/
#   env: MODE=lists with T0_LIST / T2_LIST (cluster paths of two-column lists, e.g. $S/frozen/dev_lists) instead of IDS_FILE: the DEV test of the kit.  MIN_N (default 100)  ALLOW_UNDERPOWERED=1
#        E2ONLY_LIST (local path of the capture track's confirm_plates_e2only.txt: `scene<TAB>frame,frame`; builds the derived scans and the e2only root, amendment B12)
#        STOCK_ROOT T2_ROOT VAR_ROOT QA_DIR (defaults: the nightgen2 / confirmcap layout of docs/CONFIRM_CAPTURE.md)  SSET (list set name, default confirm)  NO_TREES=1 (skip the scan-tree digests)
# It (1) deploys the commit (or reuses its deployment), (2) uploads the two input files, (3) runs ONE CPU job on the cluster that checks N >= MIN_N, that every listed scene has both captures with the right frame
# counts and a QA pass, builds the lists of the three roots and META.json, digests the scan trees and hashes the deployed tree into SEAL.json, (4) copies the small outputs back, (5) prints the COORDINATION.md
# entry and the one scoring command.  Exit status 2 = a check failed (nothing sealed).  With 300 scenes the tree digests read about 45 GB: expect 20-40 min; run this script as a BACKGROUND command (it polls squeue itself).
set -euo pipefail
COMMIT=${1:?COMMIT}; IDS=${2:-}; SUMMARY=${3:-}; NAME=${4:-sealed}
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p bouchet"
C=$(git rev-parse --short=8 "$COMMIT")
CODE=$S/frozen/code_$C
if $SSH "test -d $CODE"; then echo "deployment $CODE exists: reused (it must be the archive of $C; frz_seal verify re-hashes it anyway)"; else bash scripts/bouchet/frz_deploy.sh "$C" >/dev/null; fi
OUT=$S/frozen/confirm/$NAME
$SSH "mkdir -p $OUT/in $S/frozen/logs"
ARGS="--sset ${SSET:-confirm} --min-n ${MIN_N:-100} --commit $(git rev-parse "$COMMIT")"
[ -n "${ALLOW_UNDERPOWERED:-}" ] && ARGS+=" --allow-underpowered"
[ -n "${NO_TREES:-}" ] && ARGS+=" --no-trees"
if [ "${MODE:-ids}" = lists ]; then
  ARGS+=" --t0-list ${T0_LIST:?T0_LIST} --t2-list ${T2_LIST:?T2_LIST}"
else
  $SSH "cat > $OUT/in/ids.txt" < "$IDS"
  ARGS+=" --ids $OUT/in/ids.txt --stock-root ${STOCK_ROOT:-$S/nightgen2/gen/scans} --t2-root ${T2_ROOT:-$S/confirmcap/T2/scans} --var-root ${VAR_ROOT:-$S/confirmcap/var} --qa-dir ${QA_DIR:-$S/confirmcap/qa}"
fi
if [ -n "${E2ONLY_LIST:-}" ]; then $SSH "cat > $OUT/in/e2only.txt" < "$E2ONLY_LIST"; ARGS+=" --e2only-list $OUT/in/e2only.txt"; fi
if [ -n "$SUMMARY" ]; then $SSH "cat > $OUT/in/summary.json" < "$SUMMARY"; ARGS+=" --summary $OUT/in/summary.json"; fi
JOB=$($SSH "export CODE=$CODE OUT=$OUT SEAL_ARGS='$ARGS'; sbatch --parsable --export=ALL $CODE/scripts/bouchet/frz_seal.sbatch")
echo "frz_seal job $JOB (log $S/frozen/logs/frz_seal-$JOB.out); waiting (one wait, this script polls squeue every 30 s)"
while $SSH "squeue -h -j $JOB" 2>/dev/null | grep -q .; do sleep 30; done
$SSH "tail -3 $S/frozen/logs/frz_seal-$JOB.out"
LOCAL=results/confirm/$NAME
mkdir -p $LOCAL/lists
for f in SEAL.json META.json CHECK.json; do $SSH "cat $OUT/$f" > $LOCAL/$f 2>/dev/null || { echo "SEALING FAILED: $f missing, see the log above (exit status 2 = a check failed)"; exit 2; }; done
for r in main v3b_nom v3b_high e2only s9; do mkdir -p $LOCAL/lists/$r; for c in T0 T2; do $SSH "cat $OUT/lists/$r/$c.txt" > $LOCAL/lists/$r/$c.txt 2>/dev/null || true; done; done
echo; echo "=== COORDINATION.md entry (append it, then commit $LOCAL with explicit paths) ==="
python3 - "$LOCAL/SEAL.json" <<'PY'
import hashlib, json, sys, time
s = json.load(open(sys.argv[1]))
sys.path.insert(0, "pipeline")
from eval.frozen_seal import coordination_entry
print(coordination_entry(s, seal_sha=hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest()))
PY
echo; echo "=== THE ONE SCORING COMMAND (run only after the attestations C1 / C2 and the sealing entry exist) ==="
echo "ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet 'bash $CODE/scripts/bouchet/frz_confirm.sh $CODE $OUT'"
