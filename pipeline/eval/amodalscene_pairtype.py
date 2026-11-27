"""Partition error by contact type of the touching pair (from amodalscene_pairs.py): 'pile' = the two items overlap in plan view (one above the other),
'side' = side by side contact (no shared columns), per rule, plus item-level APE by the item's contact class.

    python eval/amodalscene_pairtype.py --pairs PAIRS_DIR --runs name=DIR:variant:skin:rule ... --out tables.md
Run JSONs need `conf` (voxel confusion against GT owner), i.e. ceiling / sam drivers. Numpy only.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def ptype(g):
    ov = g["cols_both"] / max(min(g["cols_i"], g["cols_j"]), 1)
    vf = g["vert"] / max(g["vert"] + g["lat"], 1)
    return "pile" if ov >= 0.2 else ("side" if ov < 0.05 and vf < 0.5 else "mixed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", required=True)
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    pairs = {json.load(open(f))["scene"]: json.load(open(f))["pairs"] for f in sorted(Path(a.pairs).glob("s*.json"))}
    L = ["# Partition error by contact type (GT geometry), v3 val", "",
         "Pair type from GT voxels: pile = plan-view column overlap >= 20 % of the smaller item; side = no shared columns (< 5 %) and < 50 % vertical contact faces; mixed = rest.", "",
         "| run | pair type | n pairs | n item-sides | misassigned to partner, % of own GT volume: median | p90 | mean |", "|---|---|---|---|---|---|---|"]
    npairs = {}
    for spec in a.runs:
        name, rest = spec.split("=", 1)
        d, var, skin, rule = rest.split(":")
        by = {"pile": [], "side": [], "mixed": []}
        cnt = {"pile": 0, "side": 0, "mixed": 0}
        for f in sorted(Path(d).glob("s*.json")):
            s = json.load(open(f))
            v = s["variants"].get(var, {}).get(skin)
            if not v or "conf" not in v:
                continue
            conf = {int(i): {int(j): x for j, x in m.items()} for i, m in v["conf"][rule].items()}
            for k, g in pairs.get(s["scene"], {}).items():
                x, y = map(int, k.split("-"))
                fx, fy = s["items"][str(x)].get("mesh_fill_ml") or 0, s["items"][str(y)].get("mesh_fill_ml") or 0
                if fx < 1 or fy < 1 or g["vert"] + g["lat"] < 3:
                    continue
                t = ptype(g)
                cnt[t] += 1
                by[t] += [conf.get(y, {}).get(x, 0.0) / fx, conf.get(x, {}).get(y, 0.0) / fy]
        for t in ("pile", "side", "mixed"):
            if by[t]:
                b = np.array(by[t])
                L.append(f"| {name} | {t} | {cnt[t]} | {len(b)} | {np.median(b) * 100:.1f} | {np.percentile(b, 90) * 100:.1f} | {b.mean() * 100:.1f} |")
    Path(a.out).write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
