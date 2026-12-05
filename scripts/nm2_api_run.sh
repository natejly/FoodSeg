#!/bin/bash
# MAIN/namer2: the paid arms (gpt-6.1-terra) on THIS machine, in the order N3 (free naming; N4 needs its names), N2 (chooser over the top-10), N4 (chooser over the union list), over the coverage
# plan NM2/data/plan_api.jsonl (python3 -I pipeline/eval/namer2_data.py plan; whole plates, val, dev, then the sealed FIT plates).  Idempotent: instances already in NM2/out/<arm>/<set>.jsonl are skipped and
# repeated requests are served from the request cache (NM2/llm_cache), so after a crash or a new plan just run it again.  The key is read by the runner at start (docs/NAMER2.md 0.9), never here.
#   setsid nohup bash scripts/nm2_api_run.sh > /dev/null 2>&1 &         log: NM2/logs/api_run.log
#   ARMS="N3 N4" setsid nohup bash scripts/nm2_api_run.sh ...           only the arms named (stage 2: the HOLD instances of the selected paid arm after the selection; N4 needs N3 first)
set -u
cd "$(dirname "$0")/.."
NM2=${NM2:-/home/nate/data/foodseg_main/namer2}; mkdir -p "$NM2/logs"; LOG="$NM2/logs/api_run.log"
echo "$(date -Is) nm2_api_run start (pid $$)" >> "$LOG"
for arm in ${ARMS:-N3 N2 N4}; do
  python3 -I pipeline/eval/namer2_api.py run --arm $arm --sets val dev sealed >> "$LOG" 2>&1
  rc=$?
  echo "$(date -Is) arm $arm rc=$rc" >> "$LOG"
  [ $rc = 0 ] || { echo "$(date -Is) nm2_api_run stopped after $arm (rc=$rc)" >> "$LOG"; exit $rc; }
done
echo "$(date -Is) nm2_api_run finished" >> "$LOG"
