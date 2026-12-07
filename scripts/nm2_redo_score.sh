#!/bin/bash
# MAIN/namer2: redo the FIT scoring, the selection and the paid-against-open pairs of docs/NAMER2.md section 2 from the repository alone, and compare every number with the committed files.
#   bash scripts/nm2_redo_score.sh [WORKDIR]       (about 3 minutes; local, CPU, no network, no key, no GPU; WORKDIR default /tmp/nm2_redo; nothing under results/ is written)
# Reads: results/namer2/inputs (the arms' output files, the instance tables, the spent sealed set's collector tables, the merged kcal fallback cache; copies of the files of the data root that the
#        scorer reads), results/frozen/{val,dev}, results/confirm/main, results/frozen2/hold_families.txt, results/namejudge (judge verdicts), results/namer2/identity/identity_<set>.json (the gate).
# Writes: WORKDIR/{tables.md,tables.csv,tables.json,selection.json,pairs.md,pairs.json,score.log}.  Exit 0 and the line "REPRODUCED" when tables.json, selection.json and pairs.json equal the committed ones
# (numbers to 1e-9, everything else exactly; the file hashes inside selection.json and pairs.json are not compared).  The HOLD step is not redone: it needs the committed selection (`hold --out results/namer2`
# in a clean checkout writes the same hold.* again; HOLD was scored once, see section 2).
set -uo pipefail
cd "$(dirname "$0")/.."
W=${1:-/tmp/nm2_redo}
IN=$PWD/results/namer2/inputs
rm -rf "$W"
mkdir -p "$W/identity"
cp results/namer2/identity/identity_val.json results/namer2/identity/identity_dev.json results/namer2/identity/identity_sealed.json "$W/identity/"
export NAMER2_NM2=$IN
python3 -I pipeline/eval/namer2_score.py score --arms N1 N2 N3 N4 N5 X1 X2 O1 O1p O2 --sets val dev sealed --out "$W" --collect-dir sealed="$IN/collect/sealed" \
    --cache "$IN/caches/kcal_cache_all.json" > "$W/score.log" 2>&1 || { echo "score failed:"; tail -8 "$W/score.log"; exit 1; }
python3 -I pipeline/eval/namer2_score.py select --out "$W" > "$W/select.log" 2>&1 || { echo "select failed:"; tail -5 "$W/select.log"; exit 1; }
python3 -I pipeline/eval/namer2_score.py pairs --out "$W" > "$W/pairs.log" 2>&1 || { echo "pairs failed:"; tail -5 "$W/pairs.log"; exit 1; }
python3 -I - "$W" <<'EOF'
import json, sys
from pathlib import Path
W, C = Path(sys.argv[1]), Path("results/namer2")
worst = [0.0]
def cmp(a, b, path, skip=()):
    bad = []
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            return [f"{path}: keys differ {sorted(set(a) ^ set(b))[:5]}"]
        for k in a:
            if k not in skip:
                bad += cmp(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return [f"{path}: length {len(a)} against {len(b)}"]
        for i, (x, y) in enumerate(zip(a, b)):
            bad += cmp(x, y, f"{path}[{i}]")
    elif isinstance(a, bool) or isinstance(b, bool) or a is None or b is None or isinstance(a, str) or isinstance(b, str):
        if a != b:
            bad.append(f"{path}: {a!r} against {b!r}")
    else:
        d = abs(a - b)
        worst[0] = max(worst[0], d)
        if d > 1e-9 * max(1.0, abs(a), abs(b)):
            bad.append(f"{path}: {a!r} against {b!r}")
    return bad
bad = []
for f, skip in (("tables.json", ()), ("selection.json", ("tables_json",)), ("pairs.json", ("tables_json",))):
    bad += cmp(json.loads((W / f).read_text()), json.loads((C / f).read_text()), f, skip)
sel = json.loads((W / "selection.json").read_text())
print(f"decision {sel['decision']}, selected {sel['selected']}, qualifying {sel['qualifying']}")
if bad:
    print(f"NOT REPRODUCED: {len(bad)} difference(s), first: {bad[:5]}")
    sys.exit(1)
print(f"REPRODUCED: tables.json, selection.json and pairs.json equal the committed ones (largest numeric difference {worst[0]:.3g})")
EOF
