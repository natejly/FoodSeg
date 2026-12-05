#!/bin/bash
# voldial_test_fetch.sh: fetch the cell JSONs of one batch of the one TEST event of amendment A7 (docs/VOL_DIAL.md A7) from the cluster and collect them (local; numpy / pandas only).  Run from the repo root.
#   bash scripts/voldial_test_fetch.sh NAME          NAME = tst_gt | tst_sam | dvn_gt | dvn_sam | idk_gt | idk_sam
# Output: $V/out/NAME (cell JSONs), $V/collect/NAME_{items,scenes}.csv and NAME_report.json, NAME_collect.txt (the collector's own printout, counts only).  For the TEST batches (tst_*) the collector gets the committed frozen file
# (`--allow-test results/voldial/frozen.json`: without it TEST rows are dropped).  It prints the collector's last lines (counts, error cells, missing cells) and NOTHING else of the rows: do not open the items files before the scorer.
set -euo pipefail
NAME=${1:?NAME}; G=${NAME%%_*}; KIND=${NAME#*_}
V=/home/nate/data/foodseg_main/voldial; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; D=results/voldial/test/inputs
case "$G" in tst|dvn|idk) ;; *) echo "unknown batch $NAME"; exit 2;; esac
mkdir -p $V/out/$NAME $V/collect
ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p bouchet "tar -C $S/voldial/out/$NAME --exclude=claims -cf - ." | tar -xf - -C $V/out/$NAME
ls $V/out/$NAME | grep -E "^(DONE|INCOMPLETE)_" || true
ALLOW=""; if [ "$G" = tst ]; then ALLOW="--allow-test results/voldial/frozen.json"; fi
PYTHONPATH=pipeline:. python3 -m eval.voldial_collect --root $V/out/$NAME --scans $D/scans_$G.tsv --lists $D/cells_${G}_$KIND.tsv --out-prefix $V/collect/$NAME $ALLOW > $V/collect/${NAME}_collect.txt 2>&1
tail -n 3 $V/collect/${NAME}_collect.txt | cut -c1-300
