#!/bin/bash
# Covgap (docs/COV_GAP.md): fetch the cell JSONs of one cluster batch and collect them locally (numpy / pandas only; nothing of foodscan runs here).
#   bash scripts/covgap_fetch.sh NAME CELLS_FILE      e.g.  bash scripts/covgap_fetch.sh cvg_gate results/covgap/sim/inputs/cells_gate_batch.tsv
# Output: $V/out/NAME (cell JSONs), $V/collect/NAME_{items,scenes}.csv and NAME_report.json, NAME_collect.txt.  Run from the repo root.
set -euo pipefail
NAME=${1:?NAME}; CELLS=${2:?CELLS}
V=/home/nate/data/foodseg_main/covgap; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
mkdir -p $V/out/$NAME $V/collect
ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p bouchet "tar -C $S/covgap/out/$NAME --exclude=claims -cf - ." | tar -xf - -C $V/out/$NAME
ls $V/out/$NAME | grep -E "^(DONE|INCOMPLETE)_" || true
PYTHONPATH=pipeline:. python3 -m eval.voldial_collect --root $V/out/$NAME --scans results/voldial/round1/inputs/scans.tsv --lists $CELLS --out-prefix $V/collect/$NAME > $V/collect/${NAME}_collect.txt 2>&1
tail -n 3 $V/collect/${NAME}_collect.txt | cut -c1-300
