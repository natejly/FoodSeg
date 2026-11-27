"""Dish taxonomy of the synth v3 scenes (gt.json container block) from a CSV with columns split,scene,kind,asset,square,R,H,floor,q,well_r,rim_w,wall.

    python -m eval.dish_taxonomy containers_v3.csv

Dish types: plate_round, plate_square (superellipse outline, round well), plate_scanned / bowl_scanned (GSO / YCB mesh, stand-in parameters), bowl_deep (R 55-85 mm,
H 40-75 mm), bowl_shallow (R 85-105 mm, H 32-50 mm; synth.geometry.sample_container's 30 % branch).
"""
import collections
import csv
import sys

import numpy as np


def dtype(r):
    if r["asset"]:
        return f"{r['kind']}_scanned"
    if r["kind"] == "plate":
        return "plate_square" if float(r["square"]) > 0 else "plate_round"
    return "bowl_shallow" if float(r["R"]) > 0.085 else "bowl_deep"


def main(path):
    R = list(csv.DictReader(open(path)))
    for r in R:
        r["type"] = dtype(r)
    for sp in ("train", "val", "test", "novel"):
        print(sp, dict(collections.Counter(r["type"] for r in R if r["split"] == sp)))
    dev = [r for r in R if r["split"] in ("val", "test")]
    print("\ndev (val+test) by type: n, then min / median / max of R, H, floor, q, well_r, rim_w, wall (mm; q unitless)")
    for t in sorted({r["type"] for r in R}):
        rs = [r for r in dev if r["type"] == t]
        if not rs:
            continue
        cells = []
        for k, s in (("R", 1e3), ("H", 1e3), ("floor", 1e3), ("q", 1), ("well_r", 1e3), ("rim_w", 1e3), ("wall", 1e3)):
            a = np.array([float(r[k]) * s for r in rs])
            cells.append(f"{k} {a.min():.1f}/{np.median(a):.1f}/{a.max():.1f}")
        print(f"{t} n={len(rs)}: " + "; ".join(cells))
    print("\nscanned dish assets per split:", {sp: dict(collections.Counter(r["asset"] for r in R if r["asset"] and r["split"] == sp)) for sp in ("train", "val", "test", "novel")})


if __name__ == "__main__":
    main(sys.argv[1])
