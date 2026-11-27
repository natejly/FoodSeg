"""v3 (fixed-physics nvpilot_v3) tables next to v2, same scene ids.

    python pipeline/eval/sam3d_synth_report_v3.py results/sam3d_synth/v2 results/sam3d_synth/v3 --refit 1.403 --soft soft_items.json [--out tables_v3.md]

dirs hold rows_A_{val,test}_*.json (HEAD foodscan + SAM 3D columns) and rows_B1_{val,test}*.json (carve). Items are matched on (scene, item id);
the v2 / v3 renders differ (v3 re-simulated), so 'same items' means same scene id and item id, only kept when both versions pass the filter
(true volume > 1 mL, on the container). Soft = settled by MPM (surface replaced); toppings laid on soft food are counted with them.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def load(d, tag):
    return {(r["scene"], r["item"]): r for p in sorted(Path(d).glob(f"rows_{tag}_*.json")) for r in json.loads(p.read_text()) if r["split"] in ("val", "test")}


def f(r, k):
    v = r.get(k)
    return float(v) if isinstance(v, (int, float)) and np.isfinite(v) else np.nan


def md(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("v2", type=Path); ap.add_argument("v3", type=Path)
    ap.add_argument("--refit", type=float, default=1.252); ap.add_argument("--refit-v2", type=float, default=1.252)
    ap.add_argument("--soft", type=Path); ap.add_argument("--out", default="tables_v3.md")
    a = ap.parse_args()
    V = {"v2": (load(a.v2, "A"), load(a.v2, "B1")), "v3": (load(a.v3, "A"), load(a.v3, "B1"))}
    soft = json.loads(a.soft.read_text()) if a.soft else {}
    is_soft = lambda k: bool(soft.get(f"{k[0]}:{k[1]}", {}).get("soft") or soft.get(f"{k[0]}:{k[1]}", {}).get("topping"))   # noqa: E731
    ok = lambda r: f(r, "gt_ml") > 1 and not r["off_container"] and np.isfinite(f(r, "env_ml"))                              # noqa: E731
    keys = [k for k in V["v3"][0] if k in V["v3"][1] and k in V["v2"][0] and k in V["v2"][1] and ok(V["v3"][0][k]) and ok(V["v2"][0][k])]
    g = {"v2": a.refit_v2, "v3": a.refit}

    def est(ver):
        E = {"plane envelope (A)": lambda A, B: f(A, "env_ml"), "plane / 1.28 (A)": lambda A, B: f(A, "env_ml") / 1.28,
             f"plane / refit {g[ver]:.3f} (A)": lambda A, B: f(A, "env_ml") / g[ver], "plane envelope (B1 fuse)": lambda A, B: f(B, "env_ml")}
        for k in ("0.5", "1.0", "1.5"):
            E[f"auto k={k} (B1)"] = (lambda k: lambda A, B: f(B, f"auto{k}_ml"))(k)
        E["SAM 3D extent-scaled (A)"] = lambda A, B: f(A, "ext_ml"); E["hybrid TSDF top + SAM underside (A)"] = lambda A, B: f(A, "hyb_ml")
        E["GT ideal height map"] = lambda A, B: f(A, "gt_env_ml")
        return E

    def stats(ks, ver):
        A, B = V[ver][0], V[ver][1]; out = {}
        for nm, fn in est(ver).items():
            v = [(fn(A[k], B[k]), f(A[k], "gt_ml")) for k in ks]; v = [x for x in v if np.isfinite(x[0])]
            if len(v) < 3:
                continue
            e = np.array([100 * (x[0] / x[1] - 1) for x in v])
            out[nm.replace(f" {g[ver]:.3f}", " X")] = (np.median(abs(e)), np.mean(abs(e)), np.median(e), 100 * (sum(x[0] for x in v) / sum(x[1] for x in v) - 1), len(v))
        return out

    def table(ks):
        s2, s3 = stats(ks, "v2"), stats(ks, "v3"); rows = []
        for nm in s3:
            c = s3[nm]; p = s2.get(nm)
            nmr = nm.replace(" X", f" {g['v3']:.3f}")
            rows.append([nmr, f"{c[0]:.1f}", f"{c[1]:.1f}", f"{c[2]:+.1f}", f"{c[3]:+.1f}", c[4]] + ([f"{p[0]:.1f}", f"{p[2]:+.1f}", f"{c[0] - p[0]:+.1f}", f"{c[2] - p[2]:+.1f}"] if p else ["-"] * 4))
        return md(["estimator", "v3 median APE %", "v3 mean APE %", "v3 median signed %", "v3 total bias %", "n", "v2 median APE", "v2 median signed", "d median APE", "d median signed"], rows)

    def hidden(ks, ver):
        A = V[ver][0]; rows = []
        for nm, k in (("TSDF envelope", "env_hid_mm"), ("envelope + ellipsoid", "ellip_hid_mm"), ("SAM 3D (ext, ICP)", "sam_hid_mm"), ("hybrid", "hyb_hid_mm")):
            v = np.array([f(A[x], k) for x in ks]); v = v[np.isfinite(v)]
            rows.append([nm, f"{np.median(v):.2f}", f"{np.mean(v):.2f}", len(v)])
        return rows

    def hid_table(ks):
        h2, h3 = hidden(ks, "v2"), hidden(ks, "v3")
        return md(["reconstruction", "v3 hidden-pt median mm", "v3 mean", "n", "v2 median", "v2 mean"], [h3[i] + [h2[i][1], h2[i][2]] for i in range(len(h3))])

    soft_k = [k for k in keys if is_soft(k)]; rig_k = [k for k in keys if not is_soft(k)]
    L = [f"# v3 (fixed physics) vs v2, val+test, {len(keys)} items passing the filter in both ({len(soft_k)} soft/topping, {len(rig_k)} rigid)\n"]
    for lab, ks in (("all items", keys), ("rigid items only (underside GT valid)", rig_k), ("soft (MPM) + topping items only", soft_k),
                    ("excluding leaves / topping kinds", [k for k in keys if V["v3"][0][k].get("kind") not in ("leaves", "topping")])):
        L.append(f"\n## Volume, {lab} (n = {len(ks)})\n\n{table(ks)}\n\n### hidden-point distance, {lab}\n\n{hid_table(ks)}\n")
    q = {v: np.array([f(V[v][0][k], "env_ml") / f(V[v][0][k], "gt_env_ml") for k in keys if f(V[v][0][k], "gt_env_ml") > 0]) for v in V}
    L.append("\nPlane envelope / GT height map, median [p10, p90]: " + "; ".join(f"{v}: {np.median(x):.2f} [{np.percentile(x, 10):.2f}, {np.percentile(x, 90):.2f}]" for v, x in q.items()) + "\n")
    gate = [f(V["v3"][1][k], "auto1.0_used") for k in keys]
    L.append(f"v3 auto gate: {100 * (1 - np.nanmean(gate)):.0f} % of items fell back to plane\n")
    (a.v3 / a.out).write_text("\n".join(L)); print("\n".join(L))


if __name__ == "__main__":
    main()
