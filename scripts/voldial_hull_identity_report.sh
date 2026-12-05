#!/bin/bash
# The identity check of the F7 hook (docs/VOL_DIAL.md section 3.6): fetch the batches f7_off_<x> (the new code, F7 off) and f7_on_<x> (the same cells with --hull) of the gate cell lists x in a b c d e, collect them,
# and compare every existing column (a) F7 off against the stage-A files results/voldial/gate/items_*.csv, (b) F7 on against F7 off, (c) F7 on against the stage-A files.  Exact equality (NaN equals NaN).
# Run from the repo root on the machine with the ssh control master.   bash scripts/voldial_hull_identity_report.sh [LETTERS]     (default: a b c d e)
set -uo pipefail
export PYTHONPATH=pipeline:.
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
V=/home/nate/data/foodseg_main/voldial; G=results/voldial/gate; O=results/voldial/f7
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p bouchet"
declare -A REF=([a]=items_gate_a2.csv [b]=items_gate_b.csv [c]=items_gate_c2.csv [d]=items_gate_d.csv [e]=items_gate_e2.csv)
mkdir -p $V/collect $O
rc=0
for x in ${@:-a b c d e}; do
  for mode in off on; do
    n=f7_${mode}_$x; mkdir -p $V/out/$n
    $SSH "tar -C $S/voldial/out/$n --exclude=claims -cf - ." | tar -xf - -C $V/out/$n
    python3 -m eval.voldial_collect --root $V/out/$n --lists $G/cells_gate_$x.tsv --out-prefix $V/collect/$n > $V/collect/${n}_collect.log 2>&1
    python3 - $V/collect/${n}_report.json $n <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
print(sys.argv[2], {k: r.get(k) for k in ("n_items", "n_error_cells")}, "missing_cells", len(r.get("missing_cells", [])), "budget_closure_bad", r["verify"].get("budget_closure_bad"), "budget_vs_run_volume_bad", r["verify"].get("budget_vs_run_volume_bad"))
PY
  done
  python3 -m eval.voldial_hull_identity compare --a $V/collect/f7_off_${x}_items.csv --b $G/${REF[$x]} --label "off_$x vs stage A ${REF[$x]}" --out $O/identity_off_${x}_vs_stageA.json | cut -c1-300 || rc=1
  python3 -m eval.voldial_hull_identity compare --a $V/collect/f7_on_${x}_items.csv --b $V/collect/f7_off_${x}_items.csv --label "on_$x vs off_$x" --out $O/identity_on_${x}_vs_off.json | cut -c1-300 || rc=1
  python3 -m eval.voldial_hull_identity compare --a $V/collect/f7_on_${x}_items.csv --b $G/${REF[$x]} --label "on_$x vs stage A ${REF[$x]}" --out $O/identity_on_${x}_vs_stageA.json | cut -c1-300 || rc=1
done
exit $rc
