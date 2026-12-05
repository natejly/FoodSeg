#!/bin/bash
# Round 2b (docs/VOL_DIAL_F7.md): fetch the cell JSONs of one batch from the cluster and collect them (local; numpy / pandas only, nothing of foodscan runs here).
#   bash scripts/voldial_r2b_fetch.sh NAME CELLS_FILE            e.g.  bash scripts/voldial_r2b_fetch.sh r2b results/voldial/round2b/inputs/cells_2b_gt.tsv
# Output: $V/out/NAME (cell JSONs), $V/collect/NAME_{items,scenes,hullbudget}.csv and NAME_report.json, NAME_collect.txt (the collector's own printout).  Run from the repo root.
set -euo pipefail
NAME=${1:?NAME}; CELLS=${2:?CELLS}
V=/home/nate/data/foodseg_main/voldial; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
mkdir -p $V/out/$NAME $V/collect
ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p bouchet "tar -C $S/voldial/out/$NAME --exclude=claims -cf - ." | tar -xf - -C $V/out/$NAME
ls $V/out/$NAME | grep -E "^(DONE|INCOMPLETE)_" || true
PYTHONPATH=pipeline:. python3 -m eval.voldial_collect --root $V/out/$NAME --scans results/voldial/round1/inputs/scans.tsv --lists $CELLS --out-prefix $V/collect/$NAME > $V/collect/${NAME}_collect.txt 2>&1
tail -n 3 $V/collect/${NAME}_collect.txt | cut -c1-300
