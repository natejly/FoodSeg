"""v2 volume tables (stock lift + registered oracle support) next to v1, same items.

    python pipeline/eval/sam3d_synth_report_v2.py results/sam3d_synth results/sam3d_synth/v2 [--out tables_v2.md]

v2 dir: rows_A_{val,test}_*.json (HEAD foodscan, with SAM 3D columns when evaluated) and rows_B1_{val,test}_*.json (carve).
v1 dir: the original rows_A_* / rows_B1_* (nearest-GT-point labels, unregistered GT support). Refit factor: v1 refit_used.json (GT only).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def load(d, tag):
    return [r for p in sorted(Path(d).glob(f"rows_{tag}_*.json")) for r in json.loads(p.read_text())]


def f(r, k):
    v = r.get(k)
    return float(v) if isinstance(v, (int, float)) and np.isfinite(v) else np.nan


def md(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("v1", type=Path)
    ap.add_argument("v2", type=Path)
    ap.add_argument("--out", default="tables_v2.md")
    a = ap.parse_args()
    g = json.loads((a.v1 / "refit_used.json").read_text())["all"]["weighted"]
    key = lambda r: (r["scene"], r["item"])                                              # noqa: E731
    sets = {}
    for ver, d in (("v1", a.v1), ("v2", a.v2)):
        A = {key(r): r for r in load(d, "A") if r["split"] in ("val", "test")}
        B = {key(r): r for r in load(d, "B1") if r["split"] in ("val", "test")}
        sets[ver] = (A, B)
    common = [k for k in sets["v2"][0] if k in sets["v2"][1] and k in sets["v1"][0] and k in sets["v1"][1]]
    ok = lambda r: f(r, "gt_ml") > 1 and not r["off_container"]                             # noqa: E731
    common = [k for k in common if ok(sets["v2"][0][k]) and all(np.isfinite(f(sets[v][0][k], "env_ml")) and np.isfinite(f(sets[v][1][k], "env_ml")) for v in sets)]
    EST = {"plane envelope (A)": lambda A, B: f(A, "env_ml"), "plane / 1.28 (A)": lambda A, B: f(A, "env_ml") / 1.28, f"plane / refit {g:.2f} (A)": lambda A, B: f(A, "env_ml") / g,
           "plane envelope (B1 fuse)": lambda A, B: f(B, "env_ml")}
    for k in ("0.5", "0.75", "1.0", "1.5"):
        EST[f"auto k={k} (B1)"] = (lambda k: lambda A, B: f(B, f"auto{k}_ml"))(k)
    EST["SAM 3D extent-scaled (A, per-item median over views)"] = lambda A, B: f(A, "ext_ml")
    EST["hybrid TSDF top + SAM underside (A)"] = lambda A, B: f(A, "hyb_ml")
    EST["GT ideal height map"] = lambda A, B: f(A, "gt_env_ml")

    def table(keys, ver):
        A, B = sets[ver]
        out = []
        for nm, fn in EST.items():
            v = [(fn(A[k], B[k]), f(A[k], "gt_ml"), f(A[k], "gt_env_ml")) for k in keys]
            v = [x for x in v if np.isfinite(x[0])]
            if len(v) < 3:
                continue
            e = np.array([100 * (x[0] / x[1] - 1) for x in v]); ee = np.array([100 * (x[0] / x[2] - 1) for x in v if x[2] > 0])
            out.append([nm, f"{np.median(abs(e)):.1f}", f"{np.mean(abs(e)):.1f}", f"{np.median(e):+.1f}", f"{100 * (sum(x[0] for x in v) / sum(x[1] for x in v) - 1):+.1f}", f"{np.median(ee):+.1f}", len(v)])
        return md(["estimator", "median APE %", "mean APE %", "median signed %", "total bias %", "median signed vs GT height map %", "n"], out)

    L = [f"# v2 (after adapter fix) vs v1, val+test, same {len(common)} items in both (A and B1 rows present, true volume > 1 mL, on the dish)\n"]
    subs = [("all items", common), ("excluding leaves / topping kinds", [k for k in common if sets["v2"][0][k].get("kind") not in ("leaves", "topping")]),
            ("plate", [k for k in common if sets["v2"][0][k]["container"] == "plate"]), ("bowl", [k for k in common if sets["v2"][0][k]["container"] == "bowl"]),
            ("single / pile / piece only (nv3d + procedural_piece)", [k for k in common if sets["v2"][0][k].get("kind") in ("single", "pile", "piece")])]
    for lab, ks in subs:
        L.append(f"\n## {lab} (n = {len(ks)})\n\n### v2\n\n{table(ks, 'v2')}\n\n### v1\n\n{table(ks, 'v1')}\n")
    # envelope-vs-GT-envelope per item, v1 vs v2
    q = {v: np.array([f(sets[v][0][k], "env_ml") / f(sets[v][0][k], "gt_env_ml") for k in common if f(sets[v][0][k], "gt_env_ml") > 0]) for v in sets}
    L.append("\nPlane envelope / GT height map (median [10th, 90th percentile]): " + "; ".join(f"{v}: {np.median(x):.2f} [{np.percentile(x, 10):.2f}, {np.percentile(x, 90):.2f}]" for v, x in q.items()) + "\n")
    sh = {v: np.array([f(sets[v][0][k], "icp_shift_mm") for k in common]) for v in sets}
    L.append("fused cloud to GT frame (ICP) shift, mm, median: " + "; ".join(f"{v}: {np.median(x):.1f}" for v, x in sh.items()) + "\n")
    po = {v: {sets[v][0][k]["scene"]: f(sets[v][0][k], "plane_off_mm") for k in common} for v in sets}
    L.append("fitted plane offset vs exact table (mm) median/median|.|: " + "; ".join(f"{v}: {np.median(list(x.values())):+.2f} / {np.median(np.abs(list(x.values()))):.2f}" for v, x in po.items()) + "\n")
    gate = [f(sets['v2'][1][k], 'auto1.0_used') for k in common]
    L.append(f"v2 auto gate: {100 * (1 - np.nanmean(gate)):.0f} % of items fell back to plane\n")
    (a.v2 / a.out).write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
