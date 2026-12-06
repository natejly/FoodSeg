#!/bin/bash
# Submit one array of stage 2 of track MAIN/s3dfit (docs/S3D_FIT.md A3.1) through scripts/bouchet/s3f_fit.sbatch: one task per shard, one core each.  Run from the repo root on this machine (only the allowed ssh form and `sbatch`;
# nothing runs on the login node).  LOG THE BATCH IN /home/nate/Thesis/COORDINATION.md BEFORE RUNNING THIS.  Prints the job id (one line).
#   bash scripts/bouchet/s3f_fit_submit.sh CODE_DIR KIND [NSHARD] [MEM] [TIME] [DEPENDENCY] [EXTRA]
#     KIND      gate | vsil | q6 | fits | tests | mutants       (see s3f_fit.sbatch)
#     NSHARD    the array size: gate 92, vsil 92, q6 46, fits 92 (default per KIND), tests 7 test files, mutants 8 parts
#     MEM, TIME sbatch --mem / --time (defaults per KIND from the measurements recorded in STATUS.md)
#     DEPENDENCY an sbatch --dependency string, e.g. afterok:35960000 (the fit array depends on the gate array)
#     EXTRA     selectors appended to the runner's command, e.g. "--only EASY_T0_ip_B_gt_stock --limit 1"
set -euo pipefail
CODE=${1:?code dir}; KIND=${2:?gate|vsil|q6|fits|tests|mutants}; NS=${3:-}; MEM=${4:-}; TL=${5:-}; DEP=${6:-}; EXTRA=${7:-}
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; O=$S/s3dfit/stage2
case "$KIND" in
  gate)    : "${NS:=92}";  : "${MEM:=6G}";  : "${TL:=02:00:00}" ;;
  vsil)    : "${NS:=92}";  : "${MEM:=4G}";  : "${TL:=02:00:00}" ;;
  q6)      : "${NS:=46}";  : "${MEM:=6G}";  : "${TL:=02:00:00}" ;;
  fits)    : "${NS:=92}";  : "${MEM:=8G}";  : "${TL:=12:00:00}" ;;
  tests)   : "${NS:=7}";   : "${MEM:=8G}";  : "${TL:=04:00:00}" ;;
  mutants) : "${NS:=8}";   : "${MEM:=8G}";  : "${TL:=12:00:00}" ;;
  *) echo "KIND must be gate, vsil, q6, fits, tests or mutants" >&2; exit 2 ;;
esac
LISTVAR=""
if [ "$KIND" = tests ]; then
  printf '%s\n' pipeline/tests/test_s3f_core.py pipeline/tests/test_s3f_score.py pipeline/tests/test_s3f_vsil.py pipeline/tests/test_s3f_fitrun.py pipeline/tests/test_s3f_smoke.py pipeline/tests/test_s3f_shard.py pipeline/tests/test_s3f_mutants_tool.py \
    | $SSH bouchet "mkdir -p $O/tests && cat > $O/tests/list.txt"
  LISTVAR="export LIST=$O/tests/list.txt;"
fi
if [ "$KIND" = mutants ]; then
  # the mutants are split into NS parts of about equal cost (the fit-runner selections cost most; mutants that share a selection stay together); the lists are made here and written to the cluster
  PYTHONPATH=pipeline:. python3 - "$NS" <<'PY' | $SSH bouchet "mkdir -p $O/mut && cat > $O/mut/list.txt"
import collections
import sys
from tools import s3f_mutants as M
n = int(sys.argv[1])
groups = collections.OrderedDict()
for m in M.MUTANTS:
    groups.setdefault(" ".join(m.tests), []).append(m.id)
cost = lambda k: 12 if "test_s3f_fitrun" in k else 2 if ("test_s3f_vsil" in k or "test_s3f_smoke" in k) else 1 if "test_s3f_core" in k else 0.5
items = sorted(groups.items(), key=lambda kv: -(len(kv[1]) + 1) * cost(kv[0]))
load, parts = [0.0] * n, [[] for _ in range(n)]
for k, ids in items:
    i = min(range(n), key=lambda j: load[j])
    parts[i] += ids
    load[i] += (len(ids) + 1) * cost(k)
for p in parts:
    print(",".join(p))
PY
  LISTVAR="export LIST=$O/mut/list.txt;"
fi
DEPARG=""; [ -n "$DEP" ] && DEPARG="--dependency=$DEP"
$SSH bouchet "export CODE=$CODE KIND=$KIND NSHARD=$NS EXTRA='$EXTRA'; $LISTVAR sbatch --parsable --export=ALL --array=0-$((NS - 1)) --job-name=s3f_$KIND --mem=$MEM --time=$TL $DEPARG $CODE/scripts/bouchet/s3f_fit.sbatch"
