"""Per scored GT item convexity (V_true / convex-hull volume of the item's GT surface samples, whole surface incl. the underside, as surfbias_run) for the surfbias strata of the H6 report.  GT: scoring only.

    python -m eval.heat_h6_conv --list LIST [--list LIST2 ..] --out conv.json         ({scene: {gid: {"conv": c, "vol": V}}})
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull


def scene_conv(sd: Path) -> dict:
    g = json.loads((sd / "gt.json").read_text())
    z = np.load(sd / "gt/points.npz")
    X, L = z["xyz"].astype(float), z["label"].astype(int)
    out = {}
    for it in g["items"]:
        i, v = int(it["id"]), float(it["volume_ml"])
        P = X[L == i]
        try:
            hull = float(ConvexHull(P).volume * 1e6)
        except Exception:                                                                   # noqa: BLE001
            hull = float("nan")
        out[str(i)] = {"conv": (v / hull if hull == hull and hull > 0 else None), "vol": v}
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="append", required=True, type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    res = {}
    for lst in a.list:
        for ln in lst.read_text().splitlines():
            if ln.strip():
                sd = Path(ln.split("\t")[1].strip())
                try:
                    res[sd.name] = scene_conv(sd)
                except Exception as e:                                                      # noqa: BLE001
                    print("FAIL", sd.name, repr(e), flush=True)
    a.out.write_text(json.dumps(res))
    print("wrote", a.out, len(res))


if __name__ == "__main__":
    main()
