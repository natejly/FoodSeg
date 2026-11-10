"""Compare lift_v1 regression runs with integrated_v1 (same scans): python -m eval.lift_regress_compare RUNS_DIR   (RUNS_DIR = .../e2e/runs)"""
import json
import sys
from pathlib import Path

import numpy as np

runs = Path(sys.argv[1])
for cfg in ("A", "B"):
    new, old = runs / "lift_v1/mf3d" / cfg / "raw" / cfg, runs / "integrated_v1/auto/raw" / cfg
    d, n, miss, items = [], 0, 0, 0
    for f in sorted(new.glob("*/*.json")):
        o = old / f.parent.name / f.name
        if not o.exists():
            miss += 1
            continue
        a, b = json.loads(f.read_text()), json.loads(o.read_text())
        if "result" not in a or "result" not in b:
            continue
        n += 1
        va = [(i["name"], round(i["volume_ml"], 3), round(i.get("mass_g") or 0, 3)) for i in a["result"]["items"]]
        vb = [(i["name"], round(i["volume_ml"], 3), round(i.get("mass_g") or 0, 3)) for i in b["result"]["items"]]
        items += va != vb
        d.append(abs(a["result"]["totals"]["volume_ml"] - b["result"]["totals"]["volume_ml"]))
    print(f"{cfg}: {n} scans compared ({miss} without reference), item lists/volumes/masses differing: {items}, max |d total volume| {max(d) if d else float('nan'):.4f} mL")
