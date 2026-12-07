#!/bin/bash
# Submit one array of RUN 2 of stage 2 of track MAIN/s3dfit (docs/S3D_FIT.md amendment A4, stage 2d: the DEV fits SAM x FIT with the corrected shape input) through scripts/bouchet/s3f_fit2.sbatch: one task per shard, one core
# each, OWN output and log folders (the copy of s3f_fit_submit.sh for run 1 is not used for run 2).  Run from the repo root on this machine (only the allowed ssh form and `sbatch`; nothing runs on the login node).
# LOG THE BATCH IN /home/nate/Thesis/COORDINATION.md BEFORE RUNNING THIS.  Prints the job id (one line, the last).  Without the owner's master socket NO ssh call is made (a fresh login attempt cannot succeed and counts as a
# failed login against the owner's account): the script stops with exit code 3.
#   bash scripts/bouchet/s3f_fit2_submit.sh CODE_DIR KIND [NSHARD] [MEM] [TIME] [DEPENDENCY] [EXTRA]
#     KIND       gate | tests | mutants | fits       (see s3f_fit2.sbatch)
#     NSHARD     the array size: gate 92, fits 92 (default per KIND), tests 10 test files, mutants 16 parts (130 mutants)
#     MEM, TIME  sbatch --mem / --time (defaults per KIND from the measurements of run 1, recorded in STATUS.md)
#     DEPENDENCY an sbatch --dependency string, e.g. afterok:35990001:35990002:35990003 (the fit array depends on the tests, the mutants and the gate array: it starts only if every task of the three exited 0)
#     EXTRA      selectors appended to the runner's command, e.g. "--only EASY_T0_ip_B_sam_stock --limit 1"
# The submission time is written on the cluster ($S/s3dfit/stage2/run2_submitted_<KIND>.json: epoch seconds of the cluster clock, job id, code dir): gate (d) of the run-2 gates compares every cell file's own write time
# with it.  KIND fits REFUSES to submit while $S/s3dfit/stage2/fits_run2/cells exists and holds files (run 2 starts on an empty folder; a deliberate resubmission after a failure is `RESUME=1`).
set -euo pipefail
CODE=${1:?code dir}; KIND=${2:?gate|tests|mutants|fits}; NS=${3:-}; MEM=${4:-}; TL=${5:-}; DEP=${6:-}; EXTRA=${7:-}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; O=$S/s3dfit/stage2
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
# the owner's shared connection is the only way in: no socket, no ssh call at all (`ssh -O check` only talks to the master socket and never logs in)
if [ "$(ls "$HOME/.ssh/cm" 2>/dev/null | wc -l)" -eq 0 ] || ! ssh -O check -o ControlPath="$HOME/.ssh/cm/%r@%h:%p" bouchet >/dev/null 2>&1; then
  echo "no ssh master socket (the owner has to log in): no ssh call was made" >&2; exit 3
fi
case "$CODE" in "$O"/code_run2_*) ;; *) echo "refusing: $CODE is not a run-2 code directory ($O/code_run2_<sha8>)" >&2; exit 2 ;; esac
case "$KIND" in
  gate)    : "${NS:=92}";  : "${MEM:=6G}";  : "${TL:=02:00:00}" ;;
  fits)    : "${NS:=92}";  : "${MEM:=8G}";  : "${TL:=12:00:00}" ;;
  tests)   : "${NS:=10}";   : "${MEM:=8G}";  : "${TL:=04:00:00}" ;;
  mutants) : "${NS:=16}";  : "${MEM:=8G}";  : "${TL:=12:00:00}" ;;
  *) echo "KIND must be gate, tests, mutants or fits" >&2; exit 2 ;;
esac
LISTVAR=""
if [ "$KIND" = tests ]; then
  printf '%s\n' pipeline/tests/test_s3f_core.py pipeline/tests/test_s3f_score.py pipeline/tests/test_s3f_vsil.py pipeline/tests/test_s3f_fitrun.py pipeline/tests/test_s3f_smoke.py pipeline/tests/test_s3f_shard.py \
                pipeline/tests/test_s3f_mutants_tool.py pipeline/tests/test_s3f_shapeinput.py pipeline/tests/test_s3f_gates2b.py pipeline/tests/test_s3f_fit2_scripts.py \
    | $SSH bouchet "mkdir -p $O/tests_run2 $O/logs_run2 && cat > $O/tests_run2/list.txt"
  LISTVAR="export LIST=$O/tests_run2/list.txt;"
fi
if [ "$KIND" = mutants ]; then
  # the mutants are split into NS parts of about equal cost (the fit-runner and shape-input selections cost most; mutants that share a selection stay together); the lists are made here and written to the cluster
  PYTHONPATH=pipeline:. python3 - "$NS" <<'PY' | $SSH bouchet "mkdir -p $O/mut_run2 $O/logs_run2 && cat > $O/mut_run2/list.txt"
import collections
import sys
from tools import s3f_mutants as M
n = int(sys.argv[1])
groups = collections.OrderedDict()
for m in M.MUTANTS:
    groups.setdefault(" ".join(m.tests), []).append(m.id)
cost = lambda k: 14 if "test_s3f_shapeinput" in k else 12 if "test_s3f_fitrun" in k else 4 if "test_s3f_gates2b" in k else 2 if ("test_s3f_vsil" in k or "test_s3f_smoke" in k) else 1 if "test_s3f_core" in k else 0.5
items = sorted(groups.items(), key=lambda kv: -(len(kv[1]) + 1) * cost(kv[0]))
load, parts = [0.0] * n, [[] for _ in range(n)]
for k, ids in items:
    i = min(range(n), key=lambda j: load[j])
    parts[i] += ids
    load[i] += (len(ids) + 1) * cost(k)
for p in parts:
    print(",".join(p))
PY
  LISTVAR="export LIST=$O/mut_run2/list.txt;"
fi
GUARD=""
if [ "$KIND" = fits ]; then
  # run 2 starts on an empty output folder: the runner skips finished cells, so a folder with cells of another run would be kept as results (the runner refuses cells without the run-2 tag as well)
  GUARD="if [ -d $O/fits_run2/cells ] && [ -n \"\$(ls $O/fits_run2/cells 2>/dev/null)\" ] && [ \"\${RESUME:-0}\" != 1 ]; then echo 'fits_run2/cells is not empty: run 2 starts on an empty folder (RESUME=1 for a deliberate resubmission)' >&2; exit 4; fi;"
fi
DEPARG=""; [ -n "$DEP" ] && DEPARG="--dependency=$DEP"
RES=${RESUME:-0}
$SSH bouchet "export CODE=$CODE KIND=$KIND NSHARD=$NS EXTRA='$EXTRA' RESUME=$RES; mkdir -p $O/logs_run2; $GUARD $LISTVAR E=\$(date +%s); JID=\$(sbatch --parsable --export=ALL --array=0-$((NS - 1)) --job-name=s3f2_$KIND --mem=$MEM --time=$TL $DEPARG $CODE/scripts/bouchet/s3f_fit2.sbatch) || exit \$?; printf '{\"submitted_epoch\": %s, \"kind\": \"%s\", \"job\": \"%s\", \"code\": \"%s\", \"dependency\": \"%s\"}\n' \$E $KIND \$JID $CODE '$DEP' > $O/run2_submitted_$KIND.json; echo \$JID"
