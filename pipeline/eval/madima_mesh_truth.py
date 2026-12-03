"""madima track: the secondary truth of docs/MADIMA23.md section 6.4 (c): the volume of each item's released mesh closed with a plane at its lowest point (`eval.madima_io.cap_volume`), per (meal, item name).
The xlsx volumes cannot be reproduced from the released geometry (section 1.5); this mesh-consistent reference lets the estimators be scored against the geometry that the registration, the clean range
and the oracle support all use.  Keep the output private (CSV outside git).

    python -I -m eval.madima_mesh_truth --root DATA --reg REG_DIR --out FILE.csv
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from eval import madima_io as IO
from eval import madima_register as RG


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--reg", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    rows = []
    for m in IO.list_meals(a.root):
        items = IO.meal_meshes(m["dir"])["items"]
        got = {}
        for d in IO.DISTANCES:
            reg = json.loads((a.reg / f"{m['meal']}_{d}.json").read_text())
            if "error" in reg:
                continue
            eff = RG.effective_names(reg, list(items))
            for lab, name in eff.items():
                got.setdefault(name, set()).add(tuple(sorted(reg["mesh_folders"][lab])))
        for name, groups in got.items():
            assert len(groups) == 1, (m["meal"], name, groups)
            folders = list(groups)[0]
            meshes = [IO.parse_obj(items[f]) for f in folders]
            z0 = min(float(o["v"][:, 2].min()) for o in meshes)
            v = sum(IO.cap_volume(o["v"], o["f"], z0) for o in meshes)
            rows.append({"meal": m["meal"], "item": name, "mesh_folders": "+".join(folders), "z0_cm": z0, "v_cap_ml": v})
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "items", "median v_cap", float(np.median([r["v_cap_ml"] for r in rows])))


if __name__ == "__main__":
    main()
