"""Dish-surface decomposition table by dish type (numpy only; reads eval.dish_decomp output).

    python -m eval.dish_decomp_report ROOT containers_v3.csv [--ref R2]

ROOT/<variant>/<scene>.json (variants R2 shipped, GTSURF/GTFLAT oracle dish, TABLE, RING).  Items matched in EVERY variant (scene, gt_id), paired.
Per dish type (eval.dish_taxonomy.dtype) and overall: n items, median APE / median signed error (%) per variant.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from eval.dish_taxonomy import dtype


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("csv")
    ap.add_argument("--ref", default="R2")
    a = ap.parse_args(argv)
    root = Path(a.root)
    vs = [d.name for d in sorted(root.iterdir()) if d.is_dir()]
    vs = [a.ref] + [v for v in ("GTSURF", "GTFLAT", "RING", "TABLE") if v in vs and v != a.ref]
    typ = {r["scene"]: dtype(r) for r in csv.DictReader(open(a.csv))}
    E: dict = {}
    for v in vs:
        for f in (root / v).glob("*.json"):
            j = json.loads(f.read_text())
            if "error" in j:
                continue
            for it in j["items"]:
                g, e = it.get("gt_id"), it.get("volume_ml")
                if g and e is not None and it.get("gt_volume_ml"):
                    E.setdefault((j["scene"], int(g)), {})[v] = (e / it["gt_volume_ml"] - 1, it["gt_volume_ml"])
    keys = [k for k, d in E.items() if all(v in d for v in vs)]
    print(f"variants {vs}; items matched in all: {len(keys)} of {len(E)}; scenes {len({k[0] for k in keys})}\n")
    print("| dish type | n items | " + " | ".join(f"{v} APE / signed" for v in vs) + " |\n|---|---|" + "---|" * len(vs))
    for t in sorted({typ.get(k[0], "?") for k in keys}) + ["ALL"]:
        ks = [k for k in keys if t == "ALL" or typ.get(k[0]) == t]
        cells = []
        for v in vs:
            s = np.array([E[k][v][0] for k in ks])
            cells.append(f"{100 * np.median(np.abs(s)):.1f} / {100 * np.median(s):+.1f}")
        print(f"| {t} | {len(ks)} ({len({k[0] for k in ks})} sc) | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
