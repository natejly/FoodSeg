#!/bin/bash
# One resumable round of the nightgen heat chain, run from the repo root on the laptop (needs Nate's ssh control master; no python on the login node).
#   bash scripts/bouchet/heat_ng_round.sh [COMMIT]
# 1. deploy COMMIT (default HEAD) to $P/heat/code_<sha8>  2. pull the nightgen manifest and build the todo list (accepted scenes without a SAM 3 dump; order val, test, train)
# 3. upload it, submit ONE GPU dump job (nice 500, gpu_rtx6000,gpu_h100; skipped when one is already queued / running)  4. submit the CPU chain (lists -> baseline lift -> heat field ->
# gtinfo -> H6 sample pickles) behind it.  Everything skips finished scenes, so rerunning after the nightgen manifest has grown only adds the new scenes.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p bouchet"
SCP="scp -q -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
T=$(mktemp -d)
CODE=$(bash scripts/bouchet/heat_deploy.sh "${1:-HEAD}")
$SCP bouchet:$P/nightgen/manifest.jsonl $T/manifest.jsonl
mkdir -p $T/dump/ngen
$SSH "ls $S/heat/ng/dump/ngen 2>/dev/null" | sed 's/\.npz$//' | while read s; do [ -n "$s" ] && touch $T/dump/ngen/$s.npz; done || true
(cd pipeline && python3 -m eval.heat_ng lists --manifest $T/manifest.jsonl --scans $S/nightgen/gen/scans --out $T/lists --dump-root $T/dump --field-root /nonexistent)
$SCP $T/lists/todo_dump.txt bouchet:$P/heat/ng/lists/todo_dump.txt
N=$(wc -l < $T/lists/todo_dump.txt)
JD=""
if [ "$N" -gt 0 ] && [ -z "$($SSH 'squeue -u $USER -h -n heat_ng_dump -o %i')" ]; then
  # NDUMP parallel work-stealing dump jobs (default 1; the dump skips claimed / finished scenes)
  for k in $(seq 1 ${NDUMP:-1}); do
    J=$($SSH "export CODE=$CODE LIST=$P/heat/ng/lists/todo_dump.txt; sbatch --parsable --partition=gpu_rtx6000,gpu_h100 --job-name=heat_ng_dump --export=ALL $CODE/scripts/bouchet/heat_ng_dump.sbatch")
    JD="${JD:+$JD:}$J"
  done
fi
if [ -z "$JD" ]; then JD=$($SSH 'squeue -u $USER -h -n heat_ng_dump -o %i' | paste -sd:); fi
$SSH "export CODE=$CODE DEP=$JD NSH=${NSH:-8}; bash $CODE/scripts/bouchet/heat_ng_cpu.sh"
echo "$(date -Is) round: $N scenes to dump, dump job '${JD}', code $CODE" | $SSH "cat >> $P/heat/STATUS.md"
echo "round submitted: $N scenes to dump (job '$JD'), code $CODE"
