#!/bin/bash
# The identity gate of the volume-dial harness (docs/VOL_DIAL.md 0.8 and section 1): fetch the batches gate_a2, gate_b, gate_c and the real cells from the cluster scratch, collect them, run the identity
# comparisons and copy the reports and the collected rows to results/voldial/gate/.  Run from the repo root on the machine with the ssh control master (local python, numpy / pandas only).
#   bash scripts/voldial_gate_report.sh
set -euo pipefail
export PYTHONPATH=pipeline:.
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
V=/home/nate/data/foodseg_main/voldial; G=results/voldial/gate
SP=/home/nate/data/foodseg_main/sizepolicy/collect/ACD_items.csv
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p bouchet"
for n in gate_a2 gate_b gate_c; do
  mkdir -p $V/out/$n
  $SSH "tar -C $S/voldial/out/$n --exclude=claims -cf - ." | tar -xf - -C $V/out/$n
  cat $V/out/$n/DONE_$n
  python3 -m eval.voldial_collect --root $V/out/$n --lists $G/cells_${n/a2/a}.tsv --out-prefix $V/collect/$n > /dev/null
done
python3 - <<'PY'
import pandas as pd
V = "/home/nate/data/foodseg_main/voldial/collect"
a2, b, c = (pd.read_csv(f"{V}/{n}_items.csv", low_memory=False) for n in ("gate_a2", "gate_b", "gate_c"))
pd.concat([a2, b], ignore_index=True).to_csv(f"{V}/gate_szp_items.csv", index=False)       # D (all captures) + C + the D knob-sanity stock cells: the same cell twice is the reproducibility check
a2.to_csv(f"{V}/gate_lowring_items.csv", index=False)
PY
python3 -m eval.voldial_identity szp --items $V/collect/gate_szp_items.csv --published $SP --out $G/identity_szp.json | tail -3
python3 -m eval.voldial_identity lowring --items $V/collect/gate_lowring_items.csv --published results/lowring/dev/items.csv --out $G/identity_lowring.json | tail -3
python3 -m eval.voldial_identity frozen --items $V/collect/gate_c_items.csv --published results/frozen/dev/rows_items.csv --out $G/identity_frozen.json | tail -3
mkdir -p $V/out/gate_b/real && $SSH "tar -C $S/voldial/out/gate_b/real -cf - ." | tar -xf - -C $V/out/gate_b/real
python3 -m eval.voldial_identity real --runs $V/out/gate_b/real --cells results/corrfit_real/real_cells.csv --out $G/identity_real.json | tail -3
python3 -m eval.voldial_identity directions --items $V/collect/gate_b_items.csv --out $G/directions.json > /dev/null
cp $V/collect/gate_a2_items.csv $G/items_gate_a2.csv; cp $V/collect/gate_b_items.csv $G/items_gate_b.csv; cp $V/collect/gate_c_items.csv $G/items_gate_c.csv
$SSH "cat $S/voldial/out/seal_verify_545fbc77.txt" > $G/seal_verify_545fbc77.txt
echo done
